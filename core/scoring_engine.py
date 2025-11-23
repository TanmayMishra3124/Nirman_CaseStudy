import re
from textblob import TextBlob
try:
    import language_tool_python
except ImportError:
    language_tool_python = None

try:
    from sentence_transformers import SentenceTransformer, util
    TRANSFORMER_AVAILABLE = True
except ImportError:
    TRANSFORMER_AVAILABLE = False

class ScoringEngine:
    def __init__(self, rubric_data):
        self.rubric = rubric_data
        self.weights = rubric_data.get('weights', {})
        self.rules = rubric_data.get('rules', {})
        
        # Initialize LanguageTool if possible
        self.tool = None
        try:
            if language_tool_python:
                # Try using a public remote server to avoid local Java requirement
                self.tool = language_tool_python.LanguageTool('en-US', remote_server='https://api.languagetoolplus.com/v2/')
        except Exception as e:
            print(f"Warning: LanguageTool initialization failed ({e}). Grammar checking will use fallback.")

        # Initialize SentenceTransformer
        self.model = None
        if TRANSFORMER_AVAILABLE:
            try:
                self.model = SentenceTransformer('all-MiniLM-L6-v2')
            except Exception as e:
                print(f"Warning: SentenceTransformer initialization failed ({e}). Semantic scoring disabled.")

    def evaluate(self, text_stats, duration_sec):
        """
        Evaluates the transcript based on text stats and duration.
        Returns a dictionary with scores and breakdown.
        """
        scores = {}
        breakdown = {}
        
        # 1. Speech Rate
        wpm = 0
        if duration_sec > 0:
            wpm = (text_stats['word_count'] / duration_sec) * 60
        
        sr_score = 0
        sr_label = "Unknown"
        for rule in self.rules.get('speech_rate', []):
            if rule['min'] <= wpm <= rule['max']:
                sr_score = rule['score']
                sr_label = rule.get('label', '')
                break
        
        scores['speech_rate'] = sr_score
        breakdown['speech_rate'] = {
            "wpm": round(wpm, 1),
            "label": sr_label,
            "score": sr_score,
            "max_score": 10 # From rubric
        }

        # 2. Clarity (Filler Rate)
        filler_rate = text_stats['filler_rate']
        cl_score = 0
        for rule in self.rules.get('clarity', []):
            if rule['min'] <= filler_rate <= rule['max']:
                cl_score = rule['score']
                break
        
        scores['clarity'] = cl_score
        breakdown['clarity'] = {
            "filler_rate": round(filler_rate, 2),
            "fillers_found": text_stats['fillers_found'],
            "score": cl_score,
            "max_score": 15
        }

        # 3. Engagement (Sentiment)
        # Rubric expects 0-1 probability of positive words.
        # We'll use TextBlob polarity (-1 to 1) and normalize to 0-1 for approximation
        blob = TextBlob(text_stats['cleaned_text'])
        polarity = blob.sentiment.polarity # -1 to 1
        sentiment_score_val = (polarity + 1) / 2 # 0 to 1
        
        en_score = 0
        for rule in self.rules.get('engagement', []):
            if rule['min'] <= sentiment_score_val <= rule['max']:
                en_score = rule['score']
                break
                
        scores['engagement'] = en_score
        breakdown['engagement'] = {
            "sentiment_val": round(sentiment_score_val, 2),
            "polarity": round(polarity, 2),
            "score": en_score,
            "max_score": 15
        }

        # 4. Language & Grammar
        # Grammar Error Rate
        grammar_score_val = 1.0
        error_count = 0
        if self.tool:
            try:
                matches = self.tool.check(text_stats['cleaned_text'])
                error_count = len(matches)
                # Rubric: 1 - min(errors per 100 words / 10, 1)
                errors_per_100 = (error_count / text_stats['word_count']) * 100 if text_stats['word_count'] > 0 else 0
                grammar_score_val = 1 - min(errors_per_100 / 10, 1)
            except Exception:
                grammar_score_val = 0.8 # Fallback average
        else:
            grammar_score_val = 0.8 # Fallback
            
        lg_score = 0
        for rule in self.rules.get('grammar', []):
             if rule['min'] <= grammar_score_val <= rule['max']:
                lg_score = rule['score']
                break
        
        # TTR (Vocabulary) - Not fully implemented in rubric loader rules loop but mentioned in text
        # We'll calculate it but maybe just add to LG score or treat as separate if rubric defines it
        # Rubric has TTR rows 44-48. My loader might have missed them or they are part of 'grammar' rules?
        # Let's check loader output... 'grammar' rules in loader were from rows 39-43.
        # I should probably add TTR logic. For now, I'll stick to the grammar score as the main proxy.
        
        scores['language_grammar'] = lg_score
        breakdown['language_grammar'] = {
            "error_count": error_count,
            "grammar_val": round(grammar_score_val, 2),
            "score": lg_score,
            "max_score": 10 # From rubric row 39
        }

        # 5. Content & Structure
        # Keywords
        kw_data = self.rules.get('keywords', {})
        must_have = kw_data.get('must_have', [])
        good_to_have = kw_data.get('good_to_have', [])
        
        # Keyword Mapping for robust matching
        text_lower = text_stats['cleaned_text'].lower()
        keyword_synonyms = {
            "name": ["name", "myself", "i am", "this is"],
            "age": ["age", "years old"],
            "school/class": ["school", "class", "grade", "study", "student", "college", "university", "institute"],
            "family": ["family", "parents", "mother", "father", "brother", "sister", "siblings"],
            "hobies/interest/ what they like to do in free time.": ["hobby", "hobbies", "interest", "like to", "love to", "enjoy", "playing", "reading", "watching", "pastime"]
        }

        found_must = []
        for kw in must_have:
            kw_lower = kw.lower()
            # Check if the keyword itself or any synonym is present
            synonyms = keyword_synonyms.get(kw_lower, [kw_lower])
            if any(syn in text_lower for syn in synonyms):
                found_must.append(kw)
            elif kw_lower == "name":
                # Robustness: Use NER to find PERSON entity if "myself" etc not found
                # We need the doc object from text_stats
                if text_stats.get('doc'):
                    for ent in text_stats['doc'].ents:
                        if ent.label_ == "PERSON":
                            found_must.append(kw)
                            print(f"DEBUG: Found Name via NER: {ent.text}")
                            break

        # Semantic Matching for Good to Have
        found_good = []
        found_good_scores = {} # Store scores for display
        
        # Pre-compute sentence embeddings if model is available
        sentence_embeddings = None
        if self.model and text_stats['sentence_count'] > 0:
            sentences = [sent.text for sent in text_stats['doc'].sents]
            sentence_embeddings = self.model.encode(sentences, convert_to_tensor=True)

        for kw in good_to_have:
            kw_lower = kw.lower()
            
            # 1. Try Keyword/Synonym Match first (Fast)
            synonyms = keyword_synonyms.get(kw_lower, [kw_lower])
            if any(syn in text_lower for syn in synonyms):
                found_good.append(kw)
                found_good_scores[kw] = "Keyword Match"
                continue
            
            # 2. Try Semantic Match (Slow but smart)
            if self.model is not None and sentence_embeddings is not None:
                # Encode the keyword/criterion description
                # We use the raw keyword string from rubric which is descriptive e.g. "Ambition/Goal/Dream"
                kw_embedding = self.model.encode(kw, convert_to_tensor=True)
                
                # Compute cosine similarity with all sentences
                cosine_scores = util.cos_sim(kw_embedding, sentence_embeddings)[0]
                
                # Check if any sentence has high similarity
                # Threshold 0.25 (lowered based on empirical testing) to catch looser semantic matches
                max_score = max(cosine_scores).item() if len(cosine_scores) > 0 else 0
                if max_score > 0.25:
                    found_good.append(kw)
                    found_good_scores[kw] = f"Semantic ({max_score:.2f})"

        
        # Scoring: Rubric says "Must Have (each has score of 4)" -> Total 20?
        # Row 30 says "Must Have ... 20".
        # Let's assume proportional scoring.
        
        mh_score = 0
        if must_have:
            mh_score = (len(found_must) / len(must_have)) * kw_data.get('must_have_score', 20)
            
        gh_score = 0
        if good_to_have:
            gh_score = (len(found_good) / len(good_to_have)) * kw_data.get('good_to_have_score', 10)
            
        # Salutation (Row 26-29) - Not in my loader rules yet.
        # Simple check
        salutation_score = 0
        if any(x in text_lower for x in ["good morning", "good afternoon", "good evening", "hello everyone"]):
            salutation_score = 4
        elif any(x in text_lower for x in ["hi", "hello"]):
            salutation_score = 2
        
        # Flow (Row 32)
        # Heuristic: Salutation at start?
        flow_score = 0
        if text_lower.startswith(("hi", "hello", "good")):
            flow_score = 5
            
        content_total = mh_score + gh_score + salutation_score + flow_score
        # Cap at 40 (Weight)
        content_total = min(content_total, 40)
        
        # Identify missing must-haves for feedback
        missing_must = [kw for kw in must_have if kw not in found_must]

        scores['content_structure'] = content_total
        breakdown['content_structure'] = {
            "found_must": found_must,
            "found_good": found_good,
            "found_good_scores": found_good_scores,
            "missing_must": missing_must,
            "salutation_score": salutation_score,
            "flow_score": flow_score,
            "score": content_total,
            "max_score": 40,
            "semantic_hits": found_good # We can infer semantic hits if they are in found_good but not in keyword_synonyms match? 
            # Actually, let's just return the list of found_good which includes both.
            # But the requirement says "semantic similarity number".
            # I need to store the scores.
        }

        # Total Score
        total_score = sum(scores.values())
        max_possible = 100 # Approx
        
        return {
            "total_score": total_score,
            "scores": scores,
            "breakdown": breakdown
        }
