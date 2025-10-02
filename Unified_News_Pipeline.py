"""
Unified News Content Pipeline
Integrates: Web Scraping + RSS Ingestion + AI Rewriting + Media Editing
Supports: Arabic & English content
"""

import requests
from bs4 import BeautifulSoup
import feedparser
import json
import hashlib
import time
import re
import random
from datetime import datetime, timedelta
from pathlib import Path
import logging
from urllib.parse import urljoin, urlparse
from PIL import Image, ImageDraw, ImageFilter, ImageFont

logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)


class UnifiedNewsPipeline:
    def __init__(self, data_dir="data", logo_path=None):
        self.data_dir = Path(data_dir)
        self.data_dir.mkdir(exist_ok=True)
        
        # Directories
        self.raw_data_dir = self.data_dir / "raw_items"
        self.images_dir = self.data_dir / "images"
        self.rewritten_dir = self.data_dir / "rewritten"
        self.edited_media_dir = self.data_dir / "edited_media"
        
        for dir_path in [self.raw_data_dir, self.images_dir, self.rewritten_dir, self.edited_media_dir]:
            dir_path.mkdir(exist_ok=True)
        
        self.seen_file = self.data_dir / "seen_items.json"
        self.seen_ids = self._load_seen()
        
        # Logo setup
        self.logo_path = Path(logo_path) if logo_path else None
        
        # HTTP session
        self.session = requests.Session()
        self.session.headers.update({
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36'
        })
        
        # Load rewriter synonyms
        self._load_rewriters()
    
    def _load_seen(self):
        if self.seen_file.exists():
            with open(self.seen_file, 'r', encoding='utf-8') as f:
                return set(json.load(f))
        return set()
    
    def _save_seen(self):
        with open(self.seen_file, 'w', encoding='utf-8') as f:
            json.dump(list(self.seen_ids), f, indent=2, ensure_ascii=False)
    
    def _load_rewriters(self):
        """Load synonym dictionaries for rewriting"""
        # English synonyms (subset from rewriter_en.py)
        self.en_synonyms = {
            "said": ["stated", "mentioned", "declared", "expressed"],
            "important": ["significant", "crucial", "vital", "essential"],
            "new": ["recent", "modern", "fresh", "latest"],
            "big": ["large", "huge", "massive", "substantial"],
            "good": ["excellent", "great", "positive", "favorable"],
            "fast": ["quick", "rapid", "swift", "speedy"],
            "many": ["numerous", "several", "multiple", "various"],
            "show": ["demonstrate", "display", "reveal", "indicate"],
            "make": ["create", "produce", "generate", "form"],
            "use": ["utilize", "employ", "apply", "implement"],
            "work": ["function", "operate", "perform"],
            "help": ["assist", "aid", "support", "facilitate"],
            "find": ["discover", "locate", "identify", "detect"],
            "give": ["provide", "supply", "offer", "deliver"],
            "take": ["acquire", "obtain", "receive", "capture"],
        }
        
        # Try loading Arabic synonyms from file
        try:
            ar_file = Path('arabic_synonyms.json')
            if ar_file.exists():
                with open(ar_file, 'r', encoding='utf-8') as f:
                    self.ar_synonyms = json.load(f)
                logger.info(f"Loaded {len(self.ar_synonyms)} Arabic synonyms")
            else:
                self.ar_synonyms = {}
                logger.warning("Arabic synonyms file not found")
        except Exception as e:
            self.ar_synonyms = {}
            logger.warning(f"Could not load Arabic synonyms: {e}")
    
    # ==================== SCRAPING ====================
    
    def scrape_ennahar(self, max_articles=5, max_pages=1):
        """Scrape Ennahar Online (Arabic news)"""
        logger.info("Scraping Ennahar Online...")
        base_url = "https://www.ennaharonline.com/algeria/"
        
        articles = []
        current_url = base_url
        
        for page in range(max_pages):
            if len(articles) >= max_articles:
                break
            
            html = self._get_page(current_url)
            if not html:
                break
            
            soup = BeautifulSoup(html, 'html.parser')
            container = soup.find('ul', class_='arvl')
            
            if not container:
                break
            
            for item in container.find_all('li')[:max_articles - len(articles)]:
                link_elem = item.find('a', class_='bunh')
                if not link_elem:
                    continue
                
                url = urljoin(base_url, link_elem.get('href', ''))
                title = link_elem.get_text(strip=True)
                
                date_elem = item.find('time', class_='card__mfgi')
                date_text = date_elem.get_text(strip=True) if date_elem else ""
                
                img_elem = item.find('img', class_='lazy')
                image_url = img_elem.get('data-src') if img_elem else ""
                
                article = self._extract_article(url, title, date_text, image_url, 'ennahar')
                if article:
                    articles.append(article)
                    time.sleep(2)
            
            # Get next page
            next_url = self._get_next_page_ennahar(soup, current_url)
            if not next_url or next_url == current_url:
                break
            current_url = next_url
        
        logger.info(f"Scraped {len(articles)} articles from Ennahar")
        return articles
    
    def scrape_echorouk(self, max_articles=5, max_pages=1):
        """Scrape Echorouk Online (Arabic news)"""
        logger.info("Scraping Echorouk Online...")
        base_url = "https://www.echoroukonline.com/algeria/"
        
        articles = []
        current_url = base_url
        
        for page in range(max_pages):
            if len(articles) >= max_articles:
                break
            
            html = self._get_page(current_url)
            if not html:
                break
            
            soup = BeautifulSoup(html, 'html.parser')
            container = soup.find('div', class_='ech-cgmn__mnar')
            
            if not container:
                break
            
            for item in container.find_all('div', class_='ech-card')[:max_articles - len(articles)]:
                link_elem = item.find('a')
                if not link_elem:
                    continue
                
                url = urljoin(base_url, link_elem.get('href', ''))
                title = link_elem.get_text(strip=True)
                
                date_elem = item.find('div', class_='ech-card__mtil')
                date_text = date_elem.get_text(strip=True) if date_elem else ""
                
                img_elem = item.find('img', class_='lazy')
                image_url = img_elem.get('data-src') if img_elem else ""
                
                article = self._extract_article(url, title, date_text, image_url, 'echorouk')
                if article:
                    articles.append(article)
                    time.sleep(2)
            
            # Get next page
            next_url = self._get_next_page_echorouk(soup, current_url)
            if not next_url or next_url == current_url:
                break
            current_url = next_url
        
        logger.info(f"Scraped {len(articles)} articles from Echorouk")
        return articles
    
    def ingest_from_rss(self, feed_url, max_articles=5):
        """Ingest from RSS feed"""
        logger.info(f"Ingesting from RSS: {feed_url}")
        
        articles = []
        feed = feedparser.parse(feed_url)
        
        for entry in feed.entries[:max_articles]:
            url = entry.get('link', '')
            title = entry.get('title', '')
            date_text = entry.get('published', '')
            
            if not url:
                continue
            
            article = self._extract_article(url, title, date_text, '', 'rss')
            if article:
                articles.append(article)
                time.sleep(2)
        
        logger.info(f"Ingested {len(articles)} articles from RSS")
        return articles
    
    # ==================== CORE EXTRACTION ====================
    
    def _get_page(self, url):
        try:
            response = self.session.get(url, timeout=15)
            response.raise_for_status()
            return response.text
        except Exception as e:
            logger.error(f"Error fetching {url}: {e}")
            return None
    
    def _extract_article(self, url, title, date_text, image_url, source):
        """Extract full article content"""
        try:
            html = self._get_page(url)
            if not html:
                return None
            
            soup = BeautifulSoup(html, 'html.parser')
            
            # Extract content
            content = ""
            for selector in ['.entry-content', '.post-content', '.article-content', 'article']:
                container = soup.select_one(selector)
                if container:
                    paragraphs = container.find_all('p')
                    texts = [p.get_text(strip=True) for p in paragraphs if len(p.get_text(strip=True)) > 30]
                    content = '\n\n'.join(texts)
                    if len(content) > 100:
                        break
            
            if not content:
                all_p = soup.find_all('p')
                texts = [p.get_text(strip=True) for p in all_p if len(p.get_text(strip=True)) > 50]
                content = '\n\n'.join(texts[:10])
            
            if not title:
                title_elem = soup.find('h1')
                title = title_elem.get_text(strip=True) if title_elem else "Untitled"
            
            # Download image
            local_image = None
            if image_url:
                local_image = self._download_image(image_url, source)
            
            # Create article data
            item_id = self._generate_id(url, title)
            
            if item_id in self.seen_ids:
                logger.info(f"Skipping duplicate: {title[:50]}")
                return None
            
            article_data = {
                'item_id': item_id,
                'source': source,
                'source_url': url,
                'title': title,
                'date': date_text,
                'content': content,
                'image_url': image_url,
                'local_image': local_image,
                'scraped_at': datetime.now().isoformat()
            }
            
            # Save raw article
            self._save_article(article_data)
            self.seen_ids.add(item_id)
            self._save_seen()
            
            logger.info(f"Extracted: {title[:50]}")
            return article_data
            
        except Exception as e:
            logger.error(f"Error extracting article {url}: {e}")
            return None
    
    def _download_image(self, image_url, source):
        """Download and save image"""
        try:
            response = self.session.get(image_url, timeout=10)
            response.raise_for_status()
            
            ext = image_url.split('.')[-1].split('?')[0].lower()
            if ext not in ['jpg', 'jpeg', 'png', 'gif', 'webp']:
                ext = 'jpg'
            
            filename = f"{source}_{int(time.time())}_{random.randint(1000,9999)}.{ext}"
            filepath = self.images_dir / filename
            
            with open(filepath, 'wb') as f:
                f.write(response.content)
            
            return str(filepath)
        except Exception as e:
            logger.error(f"Error downloading image: {e}")
            return None
    
    def _generate_id(self, url, title=""):
        return hashlib.md5((url + title).encode('utf-8')).hexdigest()
    
    def _save_article(self, article_data):
        """Save article to JSON"""
        filename = f"{article_data['source']}_{article_data['item_id'][:8]}.json"
        filepath = self.raw_data_dir / filename
        
        with open(filepath, 'w', encoding='utf-8') as f:
            json.dump(article_data, f, indent=2, ensure_ascii=False)
    
    def _get_next_page_ennahar(self, soup, current_url):
        """Find next page for Ennahar"""
        pagination = soup.find('div', class_='pgnt')
        if not pagination:
            return None
        
        current = pagination.find('span', class_='active')
        if current:
            next_link = current.find_next_sibling('a')
            if next_link:
                return urljoin(current_url, next_link.get('href'))
        return None
    
    def _get_next_page_echorouk(self, soup, current_url):
        """Find next page for Echorouk"""
        pagination = soup.find('div', class_='ech-pagination')
        if not pagination:
            return None
        
        current = pagination.find('span', class_='active')
        if current:
            next_link = current.find_next_sibling('a')
            if next_link:
                return urljoin(current_url, next_link.get('href'))
        return None
    
    # ==================== REWRITING ====================
    
    def _detect_language(self, text):
        """Detect if text is Arabic or English"""
        arabic_chars = sum(1 for c in text if '\u0600' <= c <= '\u06FF')
        total_alpha = sum(1 for c in text if c.isalpha())
        
        if total_alpha == 0:
            return 'en'
        
        return 'ar' if arabic_chars / total_alpha > 0.3 else 'en'
    
    def rewrite_text(self, text, change_percentage=0.4):
        """Rewrite text using synonym replacement"""
        lang = self._detect_language(text)
        synonyms = self.ar_synonyms if lang == 'ar' else self.en_synonyms
        
        if not synonyms:
            return text
        
        words = re.findall(r'\b\w+\b|\s+|[^\w\s]', text)
        result = []
        replaced = 0
        
        for word in words:
            if word.strip() and word[0].isalpha():
                clean_word = word.lower()
                
                if clean_word in synonyms and random.random() < change_percentage:
                    synonym = random.choice(synonyms[clean_word])
                    
                    # Preserve case
                    if word.isupper():
                        synonym = synonym.upper()
                    elif word.istitle():
                        synonym = synonym.capitalize()
                    
                    result.append(synonym)
                    replaced += 1
                else:
                    result.append(word)
            else:
                result.append(word)
        
        logger.info(f"Rewriting: replaced {replaced} words ({lang})")
        return ''.join(result)
    
    def rewrite_article(self, article_data):
        """Rewrite full article"""
        content = article_data.get('content', '')
        title = article_data.get('title', '')
        
        if not content:
            return None
        
        # Rewrite content
        rewritten_content = self.rewrite_text(content, change_percentage=0.4)
        rewritten_title = self.rewrite_text(title, change_percentage=0.3)
        
        result = {
            'original_title': title,
            'rewritten_title': rewritten_title,
            'original_content': content,
            'rewritten_content': rewritten_content,
            'source': article_data.get('source', ''),
            'source_url': article_data.get('source_url', ''),
            'local_image': article_data.get('local_image', ''),
            'rewritten_at': datetime.now().isoformat(),
            'language': self._detect_language(content)
        }
        
        # Save rewritten version
        filename = f"rewritten_{article_data['item_id'][:8]}.json"
        filepath = self.rewritten_dir / filename
        
        with open(filepath, 'w', encoding='utf-8') as f:
            json.dump(result, f, indent=2, ensure_ascii=False)
        
        logger.info(f"Rewritten: {rewritten_title[:50]}")
        return result
    
    # ==================== MEDIA EDITING ====================
    
    def set_logo(self, logo_path):
        """Set logo for overlaying"""
        self.logo_path = Path(logo_path)
        if not self.logo_path.exists():
            logger.error(f"Logo not found: {logo_path}")
            return False
        logger.info(f"Logo set: {logo_path}")
        return True
    
    def add_logo_to_image(self, image_path, position="bottom-right", scale=0.15, opacity=0.85):
        """Add logo overlay to image"""
        try:
            if not self.logo_path or not self.logo_path.exists():
                logger.warning("No logo set, skipping overlay")
                return image_path
            
            img = Image.open(image_path).convert("RGBA")
            logo = Image.open(self.logo_path).convert("RGBA")
            
            # Resize logo
            img_w, img_h = img.size
            logo_w = int(img_w * scale)
            logo_h = int(logo_w * logo.size[1] / logo.size[0])
            logo = logo.resize((logo_w, logo_h), Image.Resampling.LANCZOS)
            
            # Apply opacity
            if opacity < 1.0:
                alpha = logo.split()[3]
                alpha = alpha.point(lambda p: int(p * opacity))
                logo.putalpha(alpha)
            
            # Calculate position
            margin = 20
            if position == "bottom-right":
                x = img_w - logo_w - margin
                y = img_h - logo_h - margin
            elif position == "bottom-left":
                x = margin
                y = img_h - logo_h - margin
            elif position == "top-right":
                x = img_w - logo_w - margin
                y = margin
            else:  # top-left
                x = margin
                y = margin
            
            img.paste(logo, (x, y), logo)
            
            # Save
            output_path = self.edited_media_dir / f"logo_{Path(image_path).name}"
            img.convert("RGB").save(output_path, "JPEG", quality=95)
            
            logger.info(f"Logo added: {output_path.name}")
            return str(output_path)
            
        except Exception as e:
            logger.error(f"Error adding logo: {e}")
            return image_path
    
    def remove_logo_from_image(self, image_path, method="blur", blur_amount=25):
        """Remove logo from corners (auto-detect)"""
        try:
            img = Image.open(image_path).convert("RGB")
            w, h = img.size
            
            # Blur corners (20% of dimensions)
            corner_h = int(h * 0.2)
            corner_w = int(w * 0.2)
            
            corners = [
                (0, 0, corner_w, corner_h),  # top-left
                (w - corner_w, 0, w, corner_h),  # top-right
                (0, h - corner_h, corner_w, h),  # bottom-left
                (w - corner_w, h - corner_h, w, h)  # bottom-right
            ]
            
            for x1, y1, x2, y2 in corners:
                region = img.crop((x1, y1, x2, y2))
                blurred = region.filter(ImageFilter.GaussianBlur(blur_amount))
                img.paste(blurred, (x1, y1))
            
            output_path = self.edited_media_dir / f"cleaned_{Path(image_path).name}"
            img.save(output_path, quality=95)
            
            logger.info(f"Logo removed: {output_path.name}")
            return str(output_path)
            
        except Exception as e:
            logger.error(f"Error removing logo: {e}")
            return image_path
    
    # ==================== FULL PIPELINE ====================
    
    def run_full_pipeline(self, sources, max_articles_per_source=5, 
                         add_logo=True, remove_existing_logos=False,
                         rewrite=True):
        """
        Run complete pipeline: scrape -> rewrite -> edit media
        
        Args:
            sources: List of dicts with {'type': 'ennahar'/'echorouk'/'rss', 'url': '...'}
            max_articles_per_source: Articles to scrape from each source
            add_logo: Add your logo to images
            remove_existing_logos: Remove existing logos first
            rewrite: Rewrite content
        
        Returns:
            Summary of processed articles
        """
        logger.info("=" * 80)
        logger.info("STARTING FULL PIPELINE")
        logger.info("=" * 80)
        
        all_articles = []
        
        # Phase 1: Scraping/Ingestion
        logger.info("\nPHASE 1: CONTENT INGESTION")
        logger.info("-" * 80)
        
        for source in sources:
            source_type = source.get('type', '').lower()
            
            if source_type == 'ennahar':
                articles = self.scrape_ennahar(max_articles_per_source)
            elif source_type == 'echorouk':
                articles = self.scrape_echorouk(max_articles_per_source)
            elif source_type == 'rss':
                articles = self.ingest_from_rss(source['url'], max_articles_per_source)
            else:
                logger.warning(f"Unknown source type: {source_type}")
                continue
            
            all_articles.extend(articles)
        
        logger.info(f"\nIngested {len(all_articles)} total articles")
        
        # Phase 2: Rewriting
        rewritten_articles = []
        if rewrite:
            logger.info("\nPHASE 2: CONTENT REWRITING")
            logger.info("-" * 80)
            
            for article in all_articles:
                rewritten = self.rewrite_article(article)
                if rewritten:
                    rewritten_articles.append(rewritten)
            
            logger.info(f"Rewritten {len(rewritten_articles)} articles")
        
        # Phase 3: Media Editing
        logger.info("\nPHASE 3: MEDIA EDITING")
        logger.info("-" * 80)
        
        edited_media = []
        for article in all_articles:
            if article.get('local_image'):
                image_path = article['local_image']
                
                # Remove existing logos if requested
                if remove_existing_logos:
                    image_path = self.remove_logo_from_image(image_path)
                
                # Add your logo
                if add_logo:
                    image_path = self.add_logo_to_image(image_path)
                
                edited_media.append(image_path)
        
        logger.info(f"Edited {len(edited_media)} images")
        
        # Summary
        logger.info("\n" + "=" * 80)
        logger.info("PIPELINE COMPLETE")
        logger.info("=" * 80)
        logger.info(f"Total articles: {len(all_articles)}")
        logger.info(f"Rewritten: {len(rewritten_articles)}")
        logger.info(f"Images edited: {len(edited_media)}")
        logger.info(f"Output directories:")
        logger.info(f"  Raw articles: {self.raw_data_dir}")
        logger.info(f"  Rewritten: {self.rewritten_dir}")
        logger.info(f"  Media: {self.edited_media_dir}")
        
        return {
            'articles': all_articles,
            'rewritten': rewritten_articles,
            'edited_media': edited_media
        }


# ==================== EXAMPLE USAGE ====================

def main():
    # Initialize pipeline
    pipeline = UnifiedNewsPipeline(data_dir="data", logo_path="logo.png")
    
    # Define sources to scrape
    sources = [
        {'type': 'ennahar'},
        {'type': 'echorouk'},
        {'type': 'rss', 'url': 'http://rss.cnn.com/rss/cnn_topstories.rss'}
    ]
    
    # Run full pipeline
    results = pipeline.run_full_pipeline(
        sources=sources,
        max_articles_per_source=3,
        add_logo=True,
        remove_existing_logos=True,
        rewrite=True
    )
    
    print("\n✅ Pipeline complete!")
    print(f"Processed {len(results['articles'])} articles")


if __name__ == "__main__":
    main()