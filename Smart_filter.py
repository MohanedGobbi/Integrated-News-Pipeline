"""
Phase 2: Filtering & Verification System
Apply filters, keyword matching, and content verification
"""

import json
from pathlib import Path
from datetime import datetime, timedelta
import re
import logging

logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)


class ContentFilter:
    def __init__(self, config_file="filter_config.json"):
        self.config_file = Path(config_file)
        self.config = self._load_config()
    
    def _load_config(self):
        """Load filter configuration"""
        if self.config_file.exists():
            with open(self.config_file, 'r') as f:
                return json.load(f)
        else:
            # Default configuration
            return {
                'required_keywords': [],
                'excluded_keywords': [],
                'allowed_sources': [],
                'blocked_sources': [],
                'max_age_hours': 24,
                'min_text_length': 100,
                'require_image': False,
            }
    
    def save_config(self, config):
        """Save filter configuration"""
        self.config = config
        with open(self.config_file, 'w') as f:
            json.dump(config, f, indent=2)
        logger.info(f"Configuration saved to {self.config_file}")
    
    def _check_keywords(self, text, keywords, mode='any'):
        """
        Check if text contains keywords
        
        Args:
            text: Text to search
            keywords: List of keywords
            mode: 'any' (at least one) or 'all' (all keywords required)
        
        Returns:
            bool
        """
        if not keywords:
            return True
        
        text_lower = text.lower()
        matches = [kw.lower() in text_lower for kw in keywords]
        
        if mode == 'any':
            return any(matches)
        else:  # 'all'
            return all(matches)
    
    def _check_age(self, article_data, max_age_hours):
        """Check if article is recent enough"""
        if max_age_hours <= 0:
            return True  # No age limit
        
        # Try to get publish date
        publish_date = None
        
        # Check full_article data first
        if article_data.get('full_article', {}).get('publish_date'):
            try:
                publish_date = datetime.fromisoformat(
                    article_data['full_article']['publish_date']
                )
            except:
                pass
        
        # Fall back to RSS published date
        if not publish_date and article_data.get('published'):
            try:
                from dateutil import parser
                publish_date = parser.parse(article_data['published'])
            except:
                pass
        
        # If no date found, assume it's recent
        if not publish_date:
            logger.warning(f"No publish date found for {article_data.get('title', 'unknown')}")
            return True
        
        age = datetime.now(publish_date.tzinfo) - publish_date
        return age <= timedelta(hours=max_age_hours)
    
    def _check_source(self, article_data, allowed_sources, blocked_sources):
        """Check if source is allowed/blocked"""
        source_url = article_data.get('source_url', '')
        
        # Check blocked sources first
        if blocked_sources:
            for blocked in blocked_sources:
                if blocked.lower() in source_url.lower():
                    return False
        
        # Check allowed sources
        if allowed_sources:
            for allowed in allowed_sources:
                if allowed.lower() in source_url.lower():
                    return True
            return False  # Not in allowed list
        
        return True  # No restrictions
    
    def filter_article(self, article_data):
        """
        Apply all filters to an article
        
        Returns:
            dict with 'passed' (bool) and 'reasons' (list of failure reasons)
        """
        reasons = []
        
        # Get full text for keyword checking
        full_text = article_data.get('full_article', {}).get('full_text', '')
        title = article_data.get('title', '')
        combined_text = f"{title} {full_text}"
        
        # Check required keywords
        if self.config['required_keywords']:
            if not self._check_keywords(combined_text, self.config['required_keywords'], mode='any'):
                reasons.append(f"Missing required keywords: {', '.join(self.config['required_keywords'])}")
        
        # Check excluded keywords
        if self.config['excluded_keywords']:
            if self._check_keywords(combined_text, self.config['excluded_keywords'], mode='any'):
                reasons.append(f"Contains excluded keywords")
        
        # Check source
        if not self._check_source(article_data, self.config['allowed_sources'], self.config['blocked_sources']):
            reasons.append("Source not allowed or blocked")
        
        # Check age
        if not self._check_age(article_data, self.config['max_age_hours']):
            reasons.append(f"Article older than {self.config['max_age_hours']} hours")
        
        # Check text length
        if len(full_text) < self.config['min_text_length']:
            reasons.append(f"Text too short ({len(full_text)} < {self.config['min_text_length']} chars)")
        
        # Check if image required
        if self.config['require_image']:
            has_image = bool(article_data.get('full_article', {}).get('local_images'))
            if not has_image:
                reasons.append("No image found")
        
        passed = len(reasons) == 0
        
        return {
            'passed': passed,
            'reasons': reasons
        }
    
    def filter_articles_batch(self, article_files):
        """
        Filter multiple articles
        
        Args:
            article_files: List of file paths to article JSON files
        
        Returns:
            dict with 'passed' and 'filtered' lists
        """
        passed = []
        filtered = []
        
        for filepath in article_files:
            try:
                with open(filepath, 'r') as f:
                    article_data = json.load(f)
                
                result = self.filter_article(article_data)
                
                if result['passed']:
                    passed.append({
                        'filepath': str(filepath),
                        'data': article_data
                    })
                else:
                    filtered.append({
                        'filepath': str(filepath),
                        'data': article_data,
                        'reasons': result['reasons']
                    })
                    logger.info(f"Filtered: {filepath.name} - {'; '.join(result['reasons'])}")
            
            except Exception as e:
                logger.error(f"Error filtering {filepath}: {e}")
        
        logger.info(f"Filtering complete: {len(passed)} passed, {len(filtered)} filtered")
        
        return {
            'passed': passed,
            'filtered': filtered
        }


def main():
    """Example usage"""
    from pathlib import Path
    
    # Create filter
    filter_system = ContentFilter()
    
    # Example configuration
    config = {
        'required_keywords': ['technology', 'AI'],
        'excluded_keywords': ['spam', 'advertisement'],
        'allowed_sources': [],  # Empty = all allowed
        'blocked_sources': ['example-spam.com'],
        'max_age_hours': 24,
        'min_text_length': 200,
        'require_image': True,
    }
    
    filter_system.save_config(config)
    
    # Get all articles
    data_dir = Path("data/raw_items")
    if data_dir.exists():
        article_files = list(data_dir.glob("*.json"))
        
        # Filter them
        results = filter_system.filter_articles_batch(article_files)
        
        print(f"\nPassed: {len(results['passed'])} articles")
        print(f"Filtered: {len(results['filtered'])} articles")
        
        # Show some passed articles
        for article in results['passed'][:3]:
            print(f"\n✓ {article['data'].get('title', 'No title')}")


if __name__ == "__main__":
    main()
