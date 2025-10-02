"""
Simple Arabic Text Rewriter
Loads synonyms from arabic_synonyms.json
"""

import json
import random
import re

class ArabicRewriter:
    def __init__(self, synonyms_file='arabic_synonyms.json'):
        """Initialize rewriter with synonyms from file"""
        try:
            with open(synonyms_file, 'r', encoding='utf-8') as f:
                self.synonyms = json.load(f)
            print(f"✓ Loaded {len(self.synonyms)} words from {synonyms_file}")
        except FileNotFoundError:
            print(f"✗ Error: {synonyms_file} not found!")
            print("Please make sure arabic_synonyms.json is in the same folder as this script.")
            self.synonyms = {}
    
    def rewrite(self, text, change_percentage=0.5):
        """
        Rewrite text by replacing words with synonyms
        
        Args:
            text: Input Arabic text
            change_percentage: How many words to change (0.0 to 1.0)
        
        Returns:
            Rewritten text
        """
        if not self.synonyms:
            return text
        
        # Split into words (keeping punctuation and spaces)
        words = re.findall(r'\S+|\s+', text)
        
        result = []
        replaced_count = 0
        
        for word in words:
            # Check if it's a word (not whitespace or punctuation)
            if word.strip() and not word.isspace():
                # Remove punctuation for matching
                clean_word = re.sub(r'[^\w]', '', word)
                
                # Check if we should replace this word
                if clean_word in self.synonyms and random.random() < change_percentage:
                    # Get a random synonym
                    synonym = random.choice(self.synonyms[clean_word])
                    
                    # Preserve punctuation
                    punctuation = re.findall(r'[^\w]', word)
                    if punctuation:
                        result.append(synonym + ''.join(punctuation))
                    else:
                        result.append(synonym)
                    
                    replaced_count += 1
                else:
                    result.append(word)
            else:
                result.append(word)
        
        print(f"  → Replaced {replaced_count} words")
        return ''.join(result)
    
    def rewrite_multiple(self, text, num_variants=3, change_percentage=0.5):
        """Generate multiple rewritten versions"""
        variants = []
        for i in range(num_variants):
            print(f"\nGenerating variant {i+1}...")
            variants.append(self.rewrite(text, change_percentage))
        return variants


# Example usage
if __name__ == "__main__":
    # Initialize the rewriter
    rewriter = ArabicRewriter()
    
    # Example text
    text = """الذكاء الاصطناعي أصبح مهم جدا في حياة الناس اليوم. 
يمكن استخدام هذه التقنية في كثير من المجالات المختلفة.
قال الخبراء إن هذا التطور سريع ويجب أن نفهم كيف يعمل بشكل جيد."""
    
    print(f"\n{'='*60}")
    print("ORIGINAL TEXT:")
    print(f"{'='*60}")
    print(text)
    
    print(f"\n{'='*60}")
    print("REWRITTEN VERSIONS:")
    print(f"{'='*60}")
    
    # Generate 3 variants with 60% word replacement
    variants = rewriter.rewrite_multiple(text, num_variants=3, change_percentage=0.6)
    
    for i, variant in enumerate(variants, 1):
        print(f"\n--- Variant {i} ---")
        print(variant)
    
    print(f"\n{'='*60}")
    
    # Example of single rewrite
    print("\n\nSingle rewrite example:")
    short_text = "هذا الأمر مهم جدا ويجب أن نعمل بسرعة."
    print(f"Original: {short_text}")
    rewritten = rewriter.rewrite(short_text, change_percentage=0.7)
    print(f"Rewritten: {rewritten}")