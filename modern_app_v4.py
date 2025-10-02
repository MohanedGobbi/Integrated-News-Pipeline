import customtkinter as ctk
from tkinter import messagebox, filedialog
import json
from pathlib import Path
from PIL import Image, ImageTk
import threading
import time
from datetime import datetime
import re

# Import the unified pipeline
from Unified_News_Pipeline import UnifiedNewsPipeline
from Smart_filter import ContentFilter

# Import the simple rewriters
from rewriter_ar import ArabicRewriter
from rewriter_en import EnglishRewriter

# UI settings
ctk.set_appearance_mode("dark")
ctk.set_default_color_theme("blue")


class IntegratedNewsApp(ctk.CTk):
    def __init__(self):
        super().__init__()
        self.title("📰 Integrated News Pipeline")
        self.geometry("1800x1000")
        self.protocol("WM_DELETE_WINDOW", self.on_close)

        # Initialize unified pipeline
        self.pipeline = UnifiedNewsPipeline(data_dir="data", logo_path=None)
        self.filter_system = ContentFilter()
        
        # Initialize simple rewriters
        self.arabic_rewriter = ArabicRewriter()
        self.english_rewriter = EnglishRewriter()

        # State
        self.current_articles = []
        self.filtered_articles = []
        self.selected_articles = []
        self.history = []
        self.is_running = False
        self.filter_panel_visible = False
        self.article_cards = {}
        
        # Rewriter settings
        self.rewrite_percentage = 0.6  # Default 60% word replacement

        # Layout
        self.grid_columnconfigure(1, weight=1)
        self.grid_rowconfigure(0, weight=1)

        self.setup_ui()
        self.load_settings()
        self.load_existing_articles()

    def setup_ui(self):
        """Setup main UI"""
        # ==================== LEFT SIDEBAR ====================
        self.sidebar = ctk.CTkFrame(self, width=300, corner_radius=0)
        self.sidebar.grid(row=0, column=0, sticky="nsew")
        self.sidebar.grid_rowconfigure(30, weight=1)

        ctk.CTkLabel(
            self.sidebar,
            text="📰 News Pipeline",
            font=ctk.CTkFont(size=26, weight="bold")
        ).grid(row=0, column=0, padx=20, pady=(30, 15))

        # Scrape Button
        ctk.CTkButton(
            self.sidebar,
            text="🌐 Scrape News",
            command=self.show_scrape_dialog,
            height=42,
            fg_color="#3498db"
        ).grid(row=1, column=0, padx=20, pady=6, sticky="ew")

        # RSS Button
        ctk.CTkButton(
            self.sidebar,
            text="📥 Ingest RSS",
            command=self.show_rss_dialog,
            height=42
        ).grid(row=2, column=0, padx=20, pady=6, sticky="ew")

        # Filter Button
        self.filter_btn = ctk.CTkButton(
            self.sidebar,
            text="🔍 Show Filters",
            command=self.toggle_filter_panel,
            height=42
        )
        self.filter_btn.grid(row=3, column=0, padx=20, pady=6, sticky="ew")

        # Generate Button
        ctk.CTkButton(
            self.sidebar,
            text="⚡ Generate Content",
            command=self.show_generate_menu,
            height=42,
            fg_color="#2ecc71"
        ).grid(row=4, column=0, padx=20, pady=6, sticky="ew")

        # Settings Button
        ctk.CTkButton(
            self.sidebar,
            text="⚙️ Settings",
            command=self.show_settings,
            height=42
        ).grid(row=5, column=0, padx=20, pady=6, sticky="ew")

        # Selection Info
        self.selection_label = ctk.CTkLabel(
            self.sidebar,
            text="No articles selected",
            font=ctk.CTkFont(size=11),
            text_color="gray"
        )
        self.selection_label.grid(row=6, column=0, padx=20, pady=(12, 5))

        # Stats
        stats_frame = ctk.CTkFrame(self.sidebar)
        stats_frame.grid(row=7, column=0, padx=20, pady=10, sticky="ew")

        ctk.CTkLabel(stats_frame, text="Statistics", font=ctk.CTkFont(weight="bold")).pack(pady=(8, 5))
        self.stats_total = ctk.CTkLabel(stats_frame, text="Total: 0")
        self.stats_total.pack(pady=2)
        self.stats_filtered = ctk.CTkLabel(stats_frame, text="Visible: 0")
        self.stats_filtered.pack(pady=2)
        self.stats_selected = ctk.CTkLabel(stats_frame, text="Selected: 0")
        self.stats_selected.pack(pady=(2, 10))

        # Progress
        self.progress = ctk.CTkProgressBar(self.sidebar, width=240)
        self.progress.grid(row=8, column=0, padx=20, pady=(10, 5))
        self.progress.set(0)

        self.status_label = ctk.CTkLabel(
            self.sidebar,
            text="Idle",
            font=ctk.CTkFont(size=12),
            text_color="gray"
        )
        self.status_label.grid(row=9, column=0, padx=20, pady=(0, 15))

        # Export
        ctk.CTkButton(
            self.sidebar,
            text="💾 Export Selected",
            command=self.export_selected,
            height=36
        ).grid(row=10, column=0, padx=20, pady=5, sticky="ew")

        # ==================== MAIN CONTENT AREA ====================
        self.main_frame = ctk.CTkFrame(self, corner_radius=0)
        self.main_frame.grid(row=0, column=1, sticky="nsew")
        self.main_frame.grid_columnconfigure(0, weight=1)
        self.main_frame.grid_rowconfigure(1, weight=1)

        # Top Bar
        top_bar = ctk.CTkFrame(self.main_frame, height=60)
        top_bar.grid(row=0, column=0, sticky="ew", padx=0, pady=0)
        top_bar.grid_columnconfigure(1, weight=1)

        ctk.CTkLabel(top_bar, text="🔎", font=ctk.CTkFont(size=20)).grid(row=0, column=0, padx=(20, 5), pady=15)
        self.search_entry = ctk.CTkEntry(top_bar, placeholder_text="Search articles...", width=360)
        self.search_entry.grid(row=0, column=1, padx=5, pady=15, sticky="w")
        self.search_entry.bind("<KeyRelease>", self.on_search)

        select_frame = ctk.CTkFrame(top_bar, fg_color="transparent")
        select_frame.grid(row=0, column=2, padx=20, pady=15)
        ctk.CTkButton(select_frame, text="Select All", width=90, height=28, command=self.select_all).pack(side="left", padx=6)
        ctk.CTkButton(select_frame, text="Clear", width=70, height=28, command=self.clear_selection).pack(side="left", padx=6)

        # Content Area
        self.content_scroll = ctk.CTkScrollableFrame(self.main_frame)
        self.content_scroll.grid(row=1, column=0, sticky="nsew", padx=10, pady=10)
        self.content_scroll.grid_columnconfigure(0, weight=1)

        ctk.CTkLabel(
            self.content_scroll,
            text="📥 No articles loaded\n\nClick 'Scrape News' or 'Ingest RSS' to start",
            font=ctk.CTkFont(size=16),
            text_color="gray"
        ).grid(row=0, column=0, pady=100)

    # ==================== PROGRESS ====================
    def update_progress(self, message, percent):
        try:
            percent = max(0.0, min(1.0, float(percent)))
        except:
            percent = 0.0
        self.status_label.configure(text=f"{message} ({int(percent*100)}%)")
        self.progress.set(percent)
        self.update_idletasks()

    # ==================== SCRAPING ====================
    def show_scrape_dialog(self):
        dialog = ctk.CTkToplevel(self)
        dialog.title("Scrape News Sites")
        dialog.geometry("500x400")
        dialog.transient(self)

        ctk.CTkLabel(dialog, text="Select News Sources", font=ctk.CTkFont(size=18, weight="bold")).pack(pady=14)

        sources_frame = ctk.CTkFrame(dialog)
        sources_frame.pack(padx=20, pady=10, fill="both", expand=True)

        self.ennahar_var = ctk.CTkCheckBox(sources_frame, text="Ennahar Online (Arabic)", font=ctk.CTkFont(size=14))
        self.ennahar_var.pack(pady=10, anchor="w", padx=20)
        self.ennahar_var.select()

        self.echorouk_var = ctk.CTkCheckBox(sources_frame, text="Echorouk Online (Arabic)", font=ctk.CTkFont(size=14))
        self.echorouk_var.pack(pady=10, anchor="w", padx=20)
        self.echorouk_var.select()

        settings_frame = ctk.CTkFrame(sources_frame)
        settings_frame.pack(pady=15, fill="x", padx=20)

        ctk.CTkLabel(settings_frame, text="Articles per source:").pack(side="left", padx=5)
        max_articles = ctk.CTkEntry(settings_frame, width=70)
        max_articles.insert(0, "5")
        max_articles.pack(side="left", padx=5)

        ctk.CTkLabel(settings_frame, text="Pages:").pack(side="left", padx=5)
        max_pages = ctk.CTkEntry(settings_frame, width=70)
        max_pages.insert(0, "1")
        max_pages.pack(side="left", padx=5)

        def start_scrape():
            sources = []
            if self.ennahar_var.get():
                sources.append({'type': 'ennahar'})
            if self.echorouk_var.get():
                sources.append({'type': 'echorouk'})

            if not sources:
                messagebox.showerror("Error", "Please select at least one source!")
                return

            try:
                max_arts = int(max_articles.get())
                max_pgs = int(max_pages.get())
            except:
                max_arts = 5
                max_pgs = 1

            dialog.destroy()
            self.run_scraping(sources, max_arts, max_pgs)

        ctk.CTkButton(dialog, text="Start Scraping", command=start_scrape, height=40, fg_color="#3498db").pack(padx=20, pady=15, fill="x")

    def run_scraping(self, sources, max_articles, max_pages):
        def thread_fn():
            self.is_running = True
            total = len(sources)
            all_articles = []

            try:
                for idx, source in enumerate(sources):
                    source_type = source['type']
                    msg = f"Scraping {source_type}..."
                    percent = idx / total if total > 0 else 0
                    self.after(0, lambda m=msg, p=percent: self.update_progress(m, p))

                    if source_type == 'ennahar':
                        articles = self.pipeline.scrape_ennahar(max_articles, max_pages)
                    elif source_type == 'echorouk':
                        articles = self.pipeline.scrape_echorouk(max_articles, max_pages)
                    else:
                        articles = []

                    all_articles.extend(articles)
                    time.sleep(1)

                self.after(0, lambda: self.update_progress("Loading articles...", 0.8))
                self.load_existing_articles()

                self.history.append({
                    'timestamp': datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
                    'action': 'Scrape',
                    'count': len(all_articles)
                })

                self.after(0, lambda: self.update_progress("Done", 1.0))
                self.after(0, lambda: messagebox.showinfo("Scraping Complete", f"Scraped {len(all_articles)} articles"))

            except Exception as e:
                self.after(0, lambda: messagebox.showerror("Scraping Error", str(e)))
            finally:
                self.is_running = False
                time.sleep(0.2)
                self.after(0, lambda: self.update_progress("Idle", 0))

        threading.Thread(target=thread_fn, daemon=True).start()

    # ==================== RSS INGESTION ====================
    def show_rss_dialog(self):
        dialog = ctk.CTkToplevel(self)
        dialog.title("Ingest RSS Feeds")
        dialog.geometry("640x420")
        dialog.transient(self)

        ctk.CTkLabel(dialog, text="Add RSS Feeds", font=ctk.CTkFont(size=18, weight="bold")).pack(pady=14)
        ctk.CTkLabel(dialog, text="Enter RSS feed URLs (one per line):").pack(pady=6)

        feeds_text = ctk.CTkTextbox(dialog, height=220)
        feeds_text.pack(padx=20, pady=8, fill="both", expand=True)
        feeds_text.insert("1.0", "http://rss.cnn.com/rss/cnn_topstories.rss\nhttps://feeds.bbci.co.uk/news/rss.xml")

        bottom_frame = ctk.CTkFrame(dialog, fg_color="transparent")
        bottom_frame.pack(padx=20, pady=8, fill="x")
        ctk.CTkLabel(bottom_frame, text="Max items per feed:").pack(side="left", padx=6)
        max_items = ctk.CTkEntry(bottom_frame, width=70)
        max_items.insert(0, "10")
        max_items.pack(side="left", padx=6)

        def start_ingest():
            feeds = [f.strip() for f in feeds_text.get("1.0", "end").split('\n') if f.strip()]
            if not feeds:
                messagebox.showerror("Error", "Please enter at least one feed URL!")
                return
            try:
                max_val = int(max_items.get())
            except:
                max_val = 10
            dialog.destroy()
            self.run_rss_ingestion(feeds, max_val)

        ctk.CTkButton(dialog, text="Start Ingestion", command=start_ingest, height=40, fg_color="#2ecc71").pack(padx=20, pady=10, fill="x")

    def run_rss_ingestion(self, feeds, max_items):
        def thread_fn():
            self.is_running = True
            total = len(feeds)
            all_articles = []

            try:
                for idx, feed_url in enumerate(feeds):
                    msg = f"Ingesting feed {idx+1}/{total}"
                    percent = idx / total if total > 0 else 0
                    self.after(0, lambda m=msg, p=percent: self.update_progress(m, p))

                    articles = self.pipeline.ingest_from_rss(feed_url, max_items)
                    all_articles.extend(articles)
                    time.sleep(1)

                self.after(0, lambda: self.update_progress("Loading articles...", 0.8))
                self.load_existing_articles()

                self.history.append({
                    'timestamp': datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
                    'action': 'RSS Ingest',
                    'count': len(all_articles)
                })

                self.after(0, lambda: self.update_progress("Done", 1.0))
                self.after(0, lambda: messagebox.showinfo("Ingestion Complete", f"Ingested {len(all_articles)} articles"))

            except Exception as e:
                self.after(0, lambda: messagebox.showerror("Ingestion Error", str(e)))
            finally:
                self.is_running = False
                time.sleep(0.2)
                self.after(0, lambda: self.update_progress("Idle", 0))

        threading.Thread(target=thread_fn, daemon=True).start()

    # ==================== FILTERING ====================
    def toggle_filter_panel(self):
        self.filter_panel_visible = not self.filter_panel_visible
        if self.filter_panel_visible:
            self.show_filter_panel()
            self.filter_btn.configure(text="🔍 Hide Filters")
        else:
            self.hide_filter_panel()
            self.filter_btn.configure(text="🔍 Show Filters")

    def show_filter_panel(self):
        self.filter_window = ctk.CTkToplevel(self)
        self.filter_window.title("Filter Settings")
        self.filter_window.geometry("520x640")
        self.filter_window.transient(self)

        main = ctk.CTkScrollableFrame(self.filter_window)
        main.pack(fill="both", expand=True, padx=20, pady=20)

        ctk.CTkLabel(main, text="Filter Configuration", font=ctk.CTkFont(size=20, weight="bold")).pack(pady=(0, 18))

        ctk.CTkLabel(main, text="Required Keywords:", anchor="w").pack(fill="x", pady=(6, 4))
        self.filter_required = ctk.CTkEntry(main, placeholder_text="AI, technology, science")
        self.filter_required.pack(fill="x", pady=4)

        ctk.CTkLabel(main, text="Excluded Keywords:", anchor="w").pack(fill="x", pady=(6, 4))
        self.filter_excluded = ctk.CTkEntry(main, placeholder_text="celebrity, gossip")
        self.filter_excluded.pack(fill="x", pady=4)

        ctk.CTkLabel(main, text="Allowed Sources:", anchor="w").pack(fill="x", pady=(6, 4))
        self.filter_allowed_sources = ctk.CTkEntry(main, placeholder_text="cnn.com, bbc.co.uk")
        self.filter_allowed_sources.pack(fill="x", pady=4)

        ctk.CTkLabel(main, text="Blocked Sources:", anchor="w").pack(fill="x", pady=(6, 4))
        self.filter_blocked_sources = ctk.CTkEntry(main, placeholder_text="spam-site.com")
        self.filter_blocked_sources.pack(fill="x", pady=4)

        ctk.CTkLabel(main, text="Max Age (hours, 0 = no limit):", anchor="w").pack(fill="x", pady=(10, 4))
        self.filter_age = ctk.CTkEntry(main)
        self.filter_age.insert(0, "24")
        self.filter_age.pack(fill="x", pady=4)

        ctk.CTkLabel(main, text="Minimum Text Length:", anchor="w").pack(fill="x", pady=(10, 4))
        self.filter_min_length = ctk.CTkEntry(main)
        self.filter_min_length.insert(0, "100")
        self.filter_min_length.pack(fill="x", pady=4)

        self.filter_require_image = ctk.CTkCheckBox(main, text="Require Image")
        self.filter_require_image.pack(pady=10)

        btn_frame = ctk.CTkFrame(main, fg_color="transparent")
        btn_frame.pack(fill="x", pady=(16, 0))

        ctk.CTkButton(btn_frame, text="Apply Filters", command=self.apply_filters, fg_color="#2ecc71", height=38).pack(side="left", expand=True, padx=6)
        ctk.CTkButton(btn_frame, text="Reset", command=self.reset_filters, height=38).pack(side="left", expand=True, padx=6)

        self.load_filter_config()

    def hide_filter_panel(self):
        if hasattr(self, 'filter_window'):
            self.filter_window.destroy()

    def load_filter_config(self):
        config = getattr(self.filter_system, 'config', {})
        self.filter_required.delete(0, 'end')
        self.filter_required.insert(0, ', '.join(config.get('required_keywords', [])))
        self.filter_excluded.delete(0, 'end')
        self.filter_excluded.insert(0, ', '.join(config.get('excluded_keywords', [])))
        self.filter_allowed_sources.delete(0, 'end')
        self.filter_allowed_sources.insert(0, ', '.join(config.get('allowed_sources', [])))
        self.filter_blocked_sources.delete(0, 'end')
        self.filter_blocked_sources.insert(0, ', '.join(config.get('blocked_sources', [])))

    def apply_filters(self):
        try:
            config = {
                'required_keywords': [k.strip() for k in self.filter_required.get().split(',') if k.strip()],
                'excluded_keywords': [k.strip() for k in self.filter_excluded.get().split(',') if k.strip()],
                'allowed_sources': [s.strip() for s in self.filter_allowed_sources.get().split(',') if s.strip()],
                'blocked_sources': [s.strip() for s in self.filter_blocked_sources.get().split(',') if s.strip()],
                'max_age_hours': int(self.filter_age.get()) if self.filter_age.get().isdigit() else 24,
                'min_text_length': int(self.filter_min_length.get()) if self.filter_min_length.get().isdigit() else 100,
                'require_image': self.filter_require_image.get() == 1,
            }
            self.filter_system.save_config(config)
            
            article_files = [a['filepath'] for a in self.current_articles]
            results = self.filter_system.filter_articles_batch(article_files)
            passed_filepaths = {str(p['filepath']) if isinstance(p, dict) else str(p) for p in results.get('passed', [])}
            self.filtered_articles = [a for a in self.current_articles if str(a['filepath']) in passed_filepaths]
            
            self.refresh_article_list()
            self.update_stats()

            messagebox.showinfo("Filters Applied", f"Showing {len(self.filtered_articles)} of {len(self.current_articles)} articles")

        except Exception as e:
            messagebox.showerror("Filter Error", f"Failed to apply filters: {e}")

    def reset_filters(self):
        self.filtered_articles = self.current_articles.copy()
        self.refresh_article_list()
        self.update_stats()

    def detect_language(self, text):
        """Detect if text is Arabic or English"""
        if not text:
            return 'en'
        
        # Count Arabic characters
        arabic_chars = len(re.findall(r'[\u0600-\u06FF]', text))
        total_chars = len(re.findall(r'[^\s\d\W]', text))
        
        if total_chars == 0:
            return 'en'
        
        arabic_ratio = arabic_chars / total_chars
        return 'ar' if arabic_ratio > 0.3 else 'en'

    def rewrite_article_content(self, article_data):
        """Rewrite article using simple rewriters based on language detection"""
        try:
            # Get content
            content = article_data.get('content', '') or article_data.get('full_article', {}).get('full_text', '')
            title = article_data.get('title', '')
            
            if not content:
                print("No content to rewrite")
                return None
            
            # Detect language
            language = self.detect_language(content)
            print(f"Detected language: {language}")
            
            # Choose rewriter
            if language == 'ar':
                rewriter = self.arabic_rewriter
                print(f"Using Arabic rewriter with {int(self.rewrite_percentage*100)}% change rate")
            else:
                rewriter = self.english_rewriter
                print(f"Using English rewriter with {int(self.rewrite_percentage*100)}% change rate")
            
            # Rewrite content
            print(f"Original content length: {len(content)} chars")
            rewritten_content = rewriter.rewrite(content, change_percentage=self.rewrite_percentage)
            print(f"Rewritten content length: {len(rewritten_content)} chars")
            
            # Rewrite title if available
            rewritten_title = title
            if title:
                rewritten_title = rewriter.rewrite(title, change_percentage=self.rewrite_percentage)
            
            return {
                'rewritten_content': rewritten_content,
                'rewritten_title': rewritten_title,
                'metadata': {
                    'language': language,
                    'original_length': len(content),
                    'rewritten_length': len(rewritten_content),
                    'change_percentage': self.rewrite_percentage
                }
            }
        
        except Exception as e:
            print(f"Error in rewrite_article_content: {e}")
            import traceback
            traceback.print_exc()
            return None
    def show_generate_menu(self):
        if not self.selected_articles:
            messagebox.showwarning("No Selection", "Please select at least one article first!")
            return

        menu = ctk.CTkToplevel(self)
        menu.title("Generate Content")
        menu.geometry("420x360")
        menu.transient(self)

        ctk.CTkLabel(menu, text="Generate Content", font=ctk.CTkFont(size=20, weight="bold")).pack(pady=18)
        ctk.CTkLabel(menu, text=f"{len(self.selected_articles)} article(s) selected").pack(pady=6)

        ctk.CTkButton(menu, text="✏️ Rewrite Only", command=lambda: [menu.destroy(), self.generate_content("rewrite")], height=48).pack(pady=10, padx=30, fill="x")
        ctk.CTkButton(menu, text="🖼️ Add Logo to Images", command=lambda: [menu.destroy(), self.generate_content("image")], height=48).pack(pady=10, padx=30, fill="x")
        ctk.CTkButton(menu, text="⚡ Both (Rewrite + Logo)", command=lambda: [menu.destroy(), self.generate_content("both")], height=48, fg_color="#2ecc71").pack(pady=10, padx=30, fill="x")
        ctk.CTkButton(menu, text="Cancel", command=menu.destroy, height=36).pack(pady=(6, 18), padx=30, fill="x")

    def generate_content(self, mode):
        """Generate content for selected articles using simple rewriters"""
        def thread_fn():
            self.is_running = True
            total = len(self.selected_articles)

            try:
                for idx, article in enumerate(self.selected_articles):
                    self.after(0, lambda m=f"Processing {idx+1}/{total}", p=(idx/total): self.update_progress(m, p))

                    data = article['data']
                    if 'generated' not in data:
                        data['generated'] = {}

                    # Rewrite using simple rewriters
                    if mode in ("rewrite", "both"):
                        print(f"\n=== Rewriting article: {data.get('title', 'No title')[:50]}... ===")
                        rewritten = self.rewrite_article_content(data)
                        
                        if rewritten:
                            data['generated']['rewritten_content'] = rewritten['rewritten_content']
                            data['generated']['rewritten_title'] = rewritten['rewritten_title']
                            data['generated']['rewrite_metadata'] = rewritten['metadata']
                            print(f"✓ Rewrite successful")
                        else:
                            print(f"✗ Rewrite failed")

                    # Add logo
                    if mode in ("image", "both"):
                        img_path = data.get('local_image') or (data.get('full_article', {}).get('local_images', [None]) or [None])[0]
                        if img_path:
                            print(f"Adding logo to image: {img_path}")
                            edited_image = self.pipeline.add_logo_to_image(img_path)
                            if edited_image:
                                data['generated']['generated_image'] = edited_image
                                print(f"✓ Logo added successfully")
                            else:
                                print(f"✗ Logo addition failed")

                    # Save
                    with open(article['filepath'], 'w', encoding='utf-8') as f:
                        json.dump(data, f, indent=2, ensure_ascii=False)
                    
                    article['data'] = data

                    time.sleep(0.3)

                self.history.append({
                    'timestamp': datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
                    'action': mode.capitalize(),
                    'count': len(self.selected_articles)
                })

                self.after(0, lambda: self.update_progress("Done", 1.0))
                self.after(0, lambda: messagebox.showinfo("Generation Complete", f"Processed {len(self.selected_articles)} articles"))
                self.after(0, self.refresh_article_list)

            except Exception as e:
                print(f"Generation error: {e}")
                import traceback
                traceback.print_exc()
                self.after(0, lambda: messagebox.showerror("Generation Error", str(e)))
            finally:
                self.is_running = False
                time.sleep(0.2)
                self.after(0, lambda: self.update_progress("Idle", 0))

        threading.Thread(target=thread_fn, daemon=True).start()

    def generate_single_article(self, article, mode):
        """Generate content for a single article (used from preview)"""
        def thread_fn():
            self.is_running = True
            try:
                data = article['data']
                if 'generated' not in data:
                    data['generated'] = {}

                # Rewrite using simple rewriters
                if mode in ("rewrite", "both"):
                    print(f"\n=== Rewriting article: {data.get('title', 'No title')[:50]}... ===")
                    rewritten = self.rewrite_article_content(data)
                    
                    if rewritten:
                        data['generated']['rewritten_content'] = rewritten['rewritten_content']
                        data['generated']['rewritten_title'] = rewritten['rewritten_title']
                        data['generated']['rewrite_metadata'] = rewritten['metadata']
                        print(f"✓ Rewrite successful")

                # Add logo
                if mode in ("image", "both"):
                    img_path = data.get('local_image') or (data.get('full_article', {}).get('local_images', [None]) or [None])[0]
                    if img_path:
                        print(f"Adding logo to image: {img_path}")
                        edited_image = self.pipeline.add_logo_to_image(img_path)
                        if edited_image:
                            data['generated']['generated_image'] = edited_image
                            print(f"✓ Logo added successfully")

                # Save
                with open(article['filepath'], 'w', encoding='utf-8') as f:
                    json.dump(data, f, indent=2, ensure_ascii=False)
                
                article['data'] = data

            except Exception as e:
                print(f"Generation error: {e}")
                import traceback
                traceback.print_exc()
                self.after(0, lambda: messagebox.showerror("Generation Error", str(e)))
            finally:
                self.is_running = False

        thread = threading.Thread(target=thread_fn, daemon=True)
        thread.start()
        thread.join()

    # ==================== UI HELPERS ====================
    def load_existing_articles(self):
        data_dir = Path("data/raw_items")
        if not data_dir.exists():
            return

        self.current_articles = []
        for filepath in data_dir.glob("*.json"):
            try:
                with open(filepath, 'r', encoding='utf-8') as f:
                    data = json.load(f)
                    self.current_articles.append({
                        'filepath': filepath,
                        'data': data,
                        'selected': False
                    })
            except Exception as e:
                print(f"Error loading {filepath}: {e}")

        self.filtered_articles = self.current_articles.copy()
        self.refresh_article_list()
        self.update_stats()

    def refresh_article_list(self):
        for widget in self.content_scroll.winfo_children():
            widget.destroy()

        self.article_cards = {}

        if not self.filtered_articles:
            ctk.CTkLabel(
                self.content_scroll,
                text="No articles to display",
                font=ctk.CTkFont(size=14),
                text_color="gray"
            ).grid(row=0, column=0, pady=50)
            return

        self.content_scroll.grid_columnconfigure((0, 1, 2), weight=1)
        for i, article in enumerate(self.filtered_articles):
            row = i // 3
            col = i % 3
            card = self.create_article_card(article)
            card.grid(row=row, column=col, padx=10, pady=10, sticky="nsew")
            self.article_cards[str(article['filepath'])] = card

    def create_article_card(self, article):
        data = article['data']
        card = ctk.CTkFrame(self.content_scroll, corner_radius=10)
        card.grid_columnconfigure(0, weight=1)

        checkbox = ctk.CTkCheckBox(
            card,
            text="",
            command=lambda a=article: self.toggle_article_selection(a),
            width=20
        )
        checkbox.grid(row=0, column=0, padx=8, pady=6, sticky="w")

        if article.get('selected', False):
            checkbox.select()

        # Image
        img_path = data.get('local_image') or (data.get('full_article', {}).get('local_images', [None]) or [None])[0]
        if img_path and Path(img_path).exists():
            try:
                img = Image.open(img_path)
                img.thumbnail((280, 160))
                photo = ImageTk.PhotoImage(img)
                img_label = ctk.CTkLabel(card, image=photo, text="")
                img_label.image = photo
                img_label.grid(row=1, column=0, padx=10, pady=5)
            except:
                pass

        title = data.get('title', 'No title')
        ctk.CTkLabel(
            card,
            text=title[:90] + ("..." if len(title) > 90 else ""),
            font=ctk.CTkFont(size=12, weight="bold"),
            wraplength=280
        ).grid(row=2, column=0, padx=10, pady=5)

        source = data.get('source', 'Unknown')
        ctk.CTkLabel(card, text=f"📰 {source}", font=ctk.CTkFont(size=9), text_color="gray").grid(row=3, column=0, padx=10, pady=(0, 6))

        ctk.CTkButton(
            card,
            text="View Details",
            command=lambda a=article: self.show_article_preview(a),
            height=32
        ).grid(row=4, column=0, padx=10, pady=(6, 10))

        return card

    # ==================== SELECTION / STATS ====================
    def toggle_article_selection(self, article):
        article['selected'] = not article.get('selected', False)
        if article['selected']:
            if article not in self.selected_articles:
                self.selected_articles.append(article)
        else:
            if article in self.selected_articles:
                self.selected_articles.remove(article)
        self.update_stats()

    def select_all(self):
        for article in self.filtered_articles:
            article['selected'] = True
            if article not in self.selected_articles:
                self.selected_articles.append(article)
        self.refresh_article_list()
        self.update_stats()

    def clear_selection(self):
        for article in self.current_articles:
            article['selected'] = False
        self.selected_articles = []
        self.refresh_article_list()
        self.update_stats()

    def update_stats(self):
        self.stats_total.configure(text=f"Total: {len(self.current_articles)}")
        self.stats_filtered.configure(text=f"Visible: {len(self.filtered_articles)}")
        self.stats_selected.configure(text=f"Selected: {len(self.selected_articles)}")
        if self.selected_articles:
            self.selection_label.configure(text=f"{len(self.selected_articles)} article(s) selected")
        else:
            self.selection_label.configure(text="No articles selected")

    # ==================== SEARCH ====================
    def on_search(self, event=None):
        query = self.search_entry.get().lower().strip()
        if not query:
            self.filtered_articles = self.current_articles.copy()
        else:
            self.filtered_articles = [
                a for a in self.current_articles
                if query in a['data'].get('title', '').lower() or
                   query in a['data'].get('content', '').lower()
            ]
        self.refresh_article_list()
        self.update_stats()

    # ==================== PREVIEW (Enhanced from v3) ====================
    def show_article_preview(self, article):
        """Enhanced side-by-side preview with generate option"""
        preview = ctk.CTkToplevel(self)
        preview.title("Article Preview")
        preview.geometry("1400x820")
        preview.transient(self)

        data = article['data']

        # Title bar
        top_bar = ctk.CTkFrame(preview, height=60)
        top_bar.pack(fill="x", padx=0, pady=0)
        title = data.get('title', 'Article Preview')
        ctk.CTkLabel(top_bar, text=title[:120], font=ctk.CTkFont(size=16, weight="bold")).pack(pady=14, padx=18, anchor="w")

        # Split view frame
        split_frame = ctk.CTkFrame(preview)
        split_frame.pack(fill="both", expand=True, padx=18, pady=10)
        split_frame.grid_columnconfigure((0, 1), weight=1)
        split_frame.grid_rowconfigure(0, weight=1)

        # ========== LEFT: Original ==========
        left_frame = ctk.CTkFrame(split_frame)
        left_frame.grid(row=0, column=0, sticky="nsew", padx=(0, 8))

        ctk.CTkLabel(left_frame, text="📄 Original", font=ctk.CTkFont(size=14, weight="bold")).pack(pady=8)

        left_scroll = ctk.CTkScrollableFrame(left_frame)
        left_scroll.pack(fill="both", expand=True, padx=8, pady=8)

        # Original image
        img_path = data.get('local_image') or (data.get('full_article', {}).get('local_images', [None]) or [None])[0]
        if img_path and Path(img_path).exists():
            try:
                img = Image.open(img_path)
                img.thumbnail((560, 360))
                photo = ImageTk.PhotoImage(img)
                img_label = ctk.CTkLabel(left_scroll, image=photo, text="")
                img_label.image = photo
                img_label.pack(pady=8)
            except:
                pass

        # Original text
        original_text = data.get('content', '') or data.get('full_article', {}).get('full_text', 'No content')
        orig_box = ctk.CTkTextbox(left_scroll, height=300, wrap="word")
        orig_box.pack(fill="both", expand=True, pady=8)
        orig_box.insert("1.0", original_text)
        orig_box.configure(state="disabled")

        # ========== RIGHT: Generated ==========
        right_frame = ctk.CTkFrame(split_frame)
        right_frame.grid(row=0, column=1, sticky="nsew", padx=(8, 0))

        ctk.CTkLabel(right_frame, text="✨ Generated", font=ctk.CTkFont(size=14, weight="bold")).pack(pady=8)

        right_scroll = ctk.CTkScrollableFrame(right_frame)
        right_scroll.pack(fill="both", expand=True, padx=8, pady=8)

        generated = data.get('generated', {})

        if generated and (generated.get('rewritten_content') or generated.get('generated_image')):
            # Show rewritten content
            rewritten_text = generated.get('rewritten_content', '')
            if rewritten_text:
                rewrite_box = ctk.CTkTextbox(right_scroll, height=300, wrap="word")
                rewrite_box.pack(fill="both", expand=True, pady=8)
                rewrite_box.insert("1.0", rewritten_text)
                rewrite_box.configure(state="disabled")

            # Show generated/edited image
            gen_img_path = generated.get('generated_image')
            if gen_img_path and Path(gen_img_path).exists():
                try:
                    img = Image.open(gen_img_path)
                    img.thumbnail((560, 360))
                    photo = ImageTk.PhotoImage(img)
                    img_label = ctk.CTkLabel(right_scroll, image=photo, text="")
                    img_label.image = photo
                    img_label.pack(pady=8)
                except:
                    pass

            # Show metadata if available
            meta = generated.get('rewrite_metadata')
            if meta:
                meta_text = json.dumps(meta, indent=2)
                ctk.CTkLabel(right_scroll, text="Metadata:", anchor="w", font=ctk.CTkFont(size=11, weight="bold")).pack(pady=(8, 0), anchor="w")
                meta_box = ctk.CTkTextbox(right_scroll, height=120, wrap="word")
                meta_box.pack(fill="both", expand=False, pady=4)
                meta_box.insert("1.0", meta_text)
                meta_box.configure(state="disabled")

        else:
            # No generated content - show generate option
            ctk.CTkLabel(
                right_scroll, 
                text="No generated content yet.\n\nClick 'Generate' below to create a rewritten version or add logo to image.", 
                text_color="gray", 
                font=ctk.CTkFont(size=12)
            ).pack(pady=40)

        # ========== BOTTOM: Action Buttons ==========
        action_frame = ctk.CTkFrame(preview)
        action_frame.pack(fill="x", padx=18, pady=(0, 16))

        if generated and (generated.get('rewritten_content') or generated.get('generated_image')):
            # Already has generated content - show regenerate
            ctk.CTkButton(
                action_frame, 
                text="✏️ Regenerate", 
                command=lambda: [preview.destroy(), self.regenerate_article(article)], 
                height=40
            ).pack(side="left", padx=8, pady=8)
        else:
            # No generated content - show generate button
            def generate_inline():
                was_selected = article.get('selected', False)
                article['selected'] = True
                if article not in self.selected_articles:
                    self.selected_articles.append(article)
                
                self.generate_single_article(article, "both")
                
                article['selected'] = was_selected
                if not was_selected and article in self.selected_articles:
                    self.selected_articles.remove(article)
                
                preview.destroy()
                self.show_article_preview(article)

            ctk.CTkButton(
                action_frame, 
                text="✏️ Generate for this article", 
                command=generate_inline, 
                height=40,
                fg_color="#2ecc71"
            ).pack(side="left", padx=8, pady=8)

        ctk.CTkButton(action_frame, text="Close", command=preview.destroy, height=40).pack(side="right", padx=8, pady=8)

    def regenerate_article(self, article):
        """Helper to regenerate for single article"""
        was_selected = article.get('selected', False)
        article['selected'] = True
        if article not in self.selected_articles:
            self.selected_articles.append(article)
        
        self.generate_content("both")
        
        if not was_selected:
            article['selected'] = False
            if article in self.selected_articles:
                self.selected_articles.remove(article)

    # ==================== EXPORT ====================
    def export_selected(self):
        if not self.selected_articles:
            messagebox.showwarning("No Selection", "No articles selected!")
            return

        folder = filedialog.askdirectory(title="Select Export Folder")
        if not folder:
            return

        export_path = Path(folder)
        count = 0
        for article in self.selected_articles:
            try:
                filename = export_path / f"{Path(article['filepath']).name}"
                with open(filename, 'w', encoding='utf-8') as f:
                    json.dump(article['data'], f, indent=2, ensure_ascii=False)
                count += 1
            except Exception as e:
                print(f"Export error: {e}")

        messagebox.showinfo("Export Complete", f"Exported {count} articles to {folder}")

    # ==================== SETTINGS ====================
    def show_settings(self):
        settings = ctk.CTkToplevel(self)
        settings.title("Settings")
        settings.geometry("560x400")
        settings.transient(self)

        ctk.CTkLabel(settings, text="Settings", font=ctk.CTkFont(size=20, weight="bold")).pack(pady=14)

        # Logo settings
        logo_frame = ctk.CTkFrame(settings)
        logo_frame.pack(padx=20, pady=10, fill="x")
        ctk.CTkLabel(logo_frame, text="Logo File:").pack(side="left", padx=10)
        
        logo_path_var = ctk.StringVar(value="No logo selected")
        logo_label = ctk.CTkLabel(logo_frame, textvariable=logo_path_var, text_color="gray")
        logo_label.pack(side="left", padx=10)

        def select_logo():
            file_path = filedialog.askopenfilename(
                title="Select Logo",
                filetypes=[("Image files", "*.png *.jpg *.jpeg")]
            )
            if file_path:
                success = self.pipeline.set_logo(file_path)
                if success:
                    logo_path_var.set(Path(file_path).name)
                    self.save_settings({'logo_path': file_path})
                else:
                    messagebox.showerror("Error", "Failed to set logo")

        ctk.CTkButton(logo_frame, text="Browse", command=select_logo).pack(side="left", padx=10)

        # Theme settings
        theme_frame = ctk.CTkFrame(settings)
        theme_frame.pack(padx=20, pady=10, fill="x")
        ctk.CTkLabel(theme_frame, text="Theme:").pack(side="left", padx=10)

        def change_theme(choice):
            ctk.set_appearance_mode(choice)
            self.save_settings({'theme': choice})

        theme_menu = ctk.CTkOptionMenu(
            theme_frame,
            values=["Dark", "Light", "System"],
            command=change_theme
        )
        theme_menu.pack(side="left", padx=10)

        ctk.CTkButton(settings, text="Close", command=settings.destroy, height=36).pack(pady=18, padx=20, fill="x")

    def load_settings(self):
        settings_file = Path("settings.json")
        if settings_file.exists():
            try:
                with open(settings_file, 'r', encoding='utf-8') as f:
                    settings = json.load(f)
                    if 'logo_path' in settings and settings['logo_path']:
                        self.pipeline.set_logo(settings['logo_path'])
                    if 'theme' in settings:
                        ctk.set_appearance_mode(settings['theme'])
            except Exception as e:
                print(f"Error loading settings: {e}")

    def save_settings(self, new_settings):
        settings_file = Path("settings.json")
        settings = {}
        if settings_file.exists():
            try:
                with open(settings_file, 'r', encoding='utf-8') as f:
                    settings = json.load(f)
            except:
                pass
        
        settings.update(new_settings)
        
        with open(settings_file, 'w', encoding='utf-8') as f:
            json.dump(settings, f, indent=2)

    def on_close(self):
        if self.is_running:
            if messagebox.askyesno("Confirm Exit", "Operation in progress. Exit anyway?"):
                self.destroy()
        else:
            self.destroy()


def main():
    app = IntegratedNewsApp()
    app.mainloop()


if __name__ == "__main__":
    main()