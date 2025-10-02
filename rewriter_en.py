"""
Simple English Text Rewriter
Synonyms included in the code - no external files needed
"""

import random
import re

class EnglishRewriter:
    def __init__(self):
        """Initialize rewriter with built-in synonyms"""
        self.synonyms = {
            "said": ["stated", "mentioned", "declared", "expressed", "remarked"],
            "big": ["large", "huge", "massive", "enormous", "substantial"],
            "small": ["tiny", "little", "minor", "compact", "slight"],
            "good": ["excellent", "great", "fine", "wonderful", "positive"],
            "bad": ["poor", "negative", "terrible", "awful", "unfavorable"],
            "fast": ["quick", "rapid", "swift", "speedy", "prompt"],
            "slow": ["gradual", "steady", "sluggish", "unhurried"],
            "important": ["significant", "crucial", "vital", "essential", "critical"],
            "new": ["recent", "modern", "fresh", "latest", "contemporary"],
            "old": ["ancient", "aged", "previous", "former", "vintage"],
            "many": ["numerous", "several", "multiple", "various", "countless"],
            "few": ["limited", "scarce", "rare", "minimal", "handful"],
            "very": ["extremely", "highly", "greatly", "really", "exceptionally"],
            "also": ["additionally", "furthermore", "moreover", "too", "as well"],
            "became": ["turned into", "grew", "transformed"],
            "use": ["utilize", "employ", "apply", "adopt"],
            "work": ["function", "operate", "perform", "labor"],
            "can": ["are able to", "may", "could"],
            "must": ["should", "need to", "have to", "ought to"],
            "understand": ["comprehend", "grasp", "realize", "perceive"],
            "technology": ["tech", "innovation", "system", "apparatus"],
            "different": ["various", "diverse", "distinct", "separate"],
            "fields": ["areas", "domains", "sectors", "disciplines"],
            "areas": ["regions", "zones", "sectors", "fields"],
            "experts": ["specialists", "professionals", "authorities", "scholars"],
            "development": ["progress", "advancement", "growth", "evolution"],
            "properly": ["correctly", "appropriately", "suitably", "adequately"],
            "daily": ["everyday", "routine", "regular"],
            "life": ["existence", "living", "lifestyle"],
            "today": ["nowadays", "currently", "presently"],
            "has": ["possesses", "contains", "holds"],
            "works": ["functions", "operates", "performs"],
            "artificial": ["synthetic", "simulated"],
            "intelligence": ["intellect", "reasoning", "cognition"],
            "show": ["display", "demonstrate", "exhibit", "present"],
            "tell": ["inform", "notify", "explain", "relate"],
            "get": ["obtain", "receive", "acquire", "gain"],
            "give": ["provide", "supply", "offer", "grant"],
            "take": ["grab", "seize", "capture", "obtain"],
            "make": ["create", "produce", "manufacture", "construct"],
            "know": ["realize", "recognize", "understand", "comprehend"],
            "think": ["believe", "consider", "suppose", "assume"],
            "see": ["observe", "notice", "witness", "view"],
            "come": ["arrive", "approach", "reach"],
            "go": ["travel", "move", "proceed", "head"],
            "want": ["desire", "wish", "prefer", "seek"],
            "look": ["appear", "seem", "glance", "gaze"],
            "find": ["discover", "locate", "uncover", "detect"],
            "ask": ["inquire", "question", "request", "query"],
            "call": ["name", "term", "label", "designate"],
            "try": ["attempt", "endeavor", "strive", "seek"],
            "need": ["require", "necessitate", "demand"],
            "feel": ["sense", "experience", "perceive"],
            "become": ["turn into", "grow", "transform"],
            "leave": ["depart", "exit", "abandon"],
            "put": ["place", "position", "set", "lay"],
            "mean": ["signify", "indicate", "represent", "denote"],
            "keep": ["retain", "maintain", "preserve", "store"],
            "let": ["allow", "permit", "enable"],
            "begin": ["start", "commence", "initiate", "launch"],
            "seem": ["appear", "look", "sound"],
            "help": ["assist", "aid", "support", "facilitate"],
            "talk": ["speak", "converse", "communicate", "chat"],
            "turn": ["rotate", "spin", "revolve", "pivot"],
            "start": ["begin", "commence", "initiate", "launch"],
            "might": ["could", "may", "possibly"],
            "hear": ["listen", "perceive", "detect"],
            "play": ["perform", "act", "engage"],
            "run": ["operate", "function", "manage", "execute"],
            "move": ["shift", "transfer", "relocate", "transport"],
            "live": ["reside", "dwell", "inhabit", "exist"],
            "believe": ["think", "suppose", "assume", "trust"],
            "hold": ["grasp", "grip", "clutch", "carry"],
            "bring": ["carry", "transport", "deliver", "fetch"],
            "happen": ["occur", "transpire", "arise"],
            "write": ["compose", "draft", "pen", "record"],
            "provide": ["supply", "furnish", "deliver", "offer"],
            "sit": ["rest", "settle"],
            "stand": ["rise", "position", "remain"],
            "lose": ["misplace", "forfeit", "surrender"],
            "pay": ["compensate", "remunerate", "reimburse"],
            "meet": ["encounter", "gather", "assemble"],
            "include": ["contain", "comprise", "encompass"],
            "continue": ["proceed", "persist", "maintain"],
            "set": ["place", "position", "establish", "arrange"],
            "learn": ["study", "acquire", "master", "grasp"],
            "change": ["alter", "modify", "transform", "shift"],
            "lead": ["guide", "direct", "head", "conduct"],
            "watch": ["observe", "view", "monitor"],
            "follow": ["pursue", "track", "trail", "succeed"],
            "stop": ["cease", "halt", "discontinue", "terminate"],
            "create": ["produce", "generate", "form"],
            "speak": ["communicate", "express", "articulate"],
            "read": ["study", "review", "examine", "peruse"],
            "allow": ["permit", "enable", "authorize"],
            "add": ["include", "append", "attach", "incorporate"],
            "spend": ["expend", "consume", "invest"],
            "grow": ["increase", "expand", "develop", "flourish"],
            "open": ["unlock", "unseal", "unfasten"],
            "walk": ["stroll", "stride", "march", "pace"],
            "win": ["triumph", "succeed", "prevail", "conquer"],
            "offer": ["present", "suggest", "propose"],
            "remember": ["recall", "recollect", "retain"],
            "love": ["adore", "cherish", "treasure", "appreciate"],
            "consider": ["regard", "view", "deem"],
            "appear": ["seem", "emerge", "surface"],
            "buy": ["purchase", "acquire", "obtain", "procure"],
            "wait": ["pause", "delay", "hold", "stay"],
            "serve": ["assist", "attend"],
            "send": ["transmit", "dispatch", "forward", "deliver"],
            "expect": ["anticipate", "await", "predict", "foresee"],
            "build": ["construct", "erect", "establish", "develop"],
            "stay": ["remain", "persist", "endure"],
            "fall": ["drop", "descend", "decline", "plunge"],
            "cut": ["slice", "sever", "chop", "trim"],
            "reach": ["arrive", "attain", "achieve", "gain"],
            "remain": ["stay", "persist", "endure"],
            "suggest": ["propose", "recommend", "advise", "hint"],
            "raise": ["lift", "elevate", "increase", "boost"],
            "pass": ["proceed", "cross", "traverse", "succeed"],
            "sell": ["market", "trade", "vend"],
            "require": ["demand", "necessitate"],
            "report": ["announce", "state", "declare", "inform"],
            "decide": ["determine", "resolve", "conclude", "choose"],
            "pull": ["drag", "tug", "haul", "draw"],
            "break": ["shatter", "crack", "fracture", "split"],
            "general": ["overall", "common", "universal"],
            "high": ["tall", "elevated", "lofty"],
            "sure": ["certain", "confident", "positive"],
            "white": ["pale", "light", "bright"],
            "question": ["query", "inquiry", "matter"],
            "social": ["communal", "collective", "public"],
            "low": ["reduced", "minimal", "inferior"],
            "early": ["premature", "prompt", "timely"],
            "public": ["common", "communal", "civic"],
            "able": ["capable", "competent", "qualified"],
            "best": ["finest", "optimal", "greatest"],
            "possible": ["potential", "feasible", "viable"],
            "local": ["regional", "neighborhood", "community"],
            "late": ["delayed", "tardy", "overdue"],
            "hard": ["difficult", "tough", "challenging"],
            "major": ["significant", "main", "primary"],
            "better": ["superior", "improved", "enhanced"],
            "economic": ["financial", "monetary", "fiscal"],
            "strong": ["powerful", "robust", "sturdy"],
            "several": ["various", "multiple", "numerous"],
            "special": ["particular", "specific", "unique"],
            "certain": ["specific", "particular", "definite"],
            "clear": ["obvious", "evident", "apparent"],
            "whole": ["entire", "complete", "full"],
            "large": ["big", "huge", "substantial"],
            "small": ["little", "tiny", "compact"],
            "common": ["usual", "typical", "ordinary"],
            "poor": ["impoverished", "needy", "underprivileged"],
            "particular": ["specific", "certain", "individual"],
            "full": ["complete", "entire", "total"],
            "easy": ["simple", "straightforward", "effortless"],
            "ready": ["prepared", "set", "willing"],
            "simple": ["basic", "plain", "straightforward"],
            "quality": ["standard", "caliber", "grade"],
            "pressure": ["stress", "strain", "tension"],
            "accept": ["receive", "approve", "agree"],
            "recent": ["latest", "current", "modern"]
        }
        
        print(f"✓ Loaded {len(self.synonyms)} words")
    
    def rewrite(self, text, change_percentage=0.5):
        """
        Rewrite text by replacing words with synonyms
        
        Args:
            text: Input English text
            change_percentage: How many words to change (0.0 to 1.0)
        
        Returns:
            Rewritten text
        """
        # Split into words (keeping punctuation and spaces)
        words = re.findall(r'\b\w+\b|\s+|[^\w\s]', text)
        
        result = []
        replaced_count = 0
        
        for word in words:
            # Check if it's a word (not whitespace or punctuation)
            if word.strip() and word[0].isalpha():
                # Check case (uppercase, title, lowercase)
                is_upper = word.isupper()
                is_title = word.istitle()
                
                # Convert to lowercase for matching
                clean_word = word.lower()
                
                # Check if we should replace this word
                if clean_word in self.synonyms and random.random() < change_percentage:
                    # Get a random synonym
                    synonym = random.choice(self.synonyms[clean_word])
                    
                    # Preserve original case
                    if is_upper:
                        synonym = synonym.upper()
                    elif is_title:
                        synonym = synonym.capitalize()
                    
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
    rewriter = EnglishRewriter()
    
    # Example text
    text = """Artificial intelligence has became very important in our daily life today. 
We can use this new technology in many different fields and areas.
Experts said that this fast development is good and we must understand how it works properly."""
    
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
    short_text = "This is very important and we must work fast."
    print(f"Original: {short_text}")
    rewritten = rewriter.rewrite(short_text, change_percentage=0.7)
    print(f"Rewritten: {rewritten}")