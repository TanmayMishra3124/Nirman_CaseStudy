import spacy
import re

class TextProcessing:
    def __init__(self, model="en_core_web_sm"):
        try:
            self.nlp = spacy.load(model)
        except OSError:
            # Fallback if model isn't found (should be installed)
            from spacy.cli import download
            download(model)
            self.nlp = spacy.load(model)
            
        self.fillers_list = [
            "um", "uh", "like", "you know", "so", "actually", 
            "basically", "right", "i mean", "well", "kinda", 
            "sort of", "okay", "hmm", "ah"
        ]

    def process(self, text):
        """
        Analyzes the text and returns a dictionary of statistics and the doc object.
        """
        doc = self.nlp(text)
        
        # Basic counts
        words = [token.text for token in doc if not token.is_punct and not token.is_space]
        sentences = list(doc.sents)
        word_count = len(words)
        sentence_count = len(sentences)
        avg_sentence_length = word_count / sentence_count if sentence_count > 0 else 0
        
        # Filler detection
        fillers_found = []
        text_lower = text.lower()
        for filler in self.fillers_list:
            # Simple regex to find whole words
            matches = re.findall(r'\b' + re.escape(filler) + r'\b', text_lower)
            fillers_found.extend(matches)
            
        filler_count = len(fillers_found)
        filler_rate = (filler_count / word_count * 100) if word_count > 0 else 0
        
        # Entity extraction (for keyword matching)
        entities = [ent.text for ent in doc.ents]
        
        return {
            "doc": doc,
            "word_count": word_count,
            "sentence_count": sentence_count,
            "avg_sentence_length": avg_sentence_length,
            "filler_count": filler_count,
            "filler_rate": filler_rate,
            "fillers_found": fillers_found,
            "entities": entities,
            "cleaned_text": " ".join(words)
        }

    def get_lemmas(self, text):
        doc = self.nlp(text)
        return {token.lemma_.lower() for token in doc if not token.is_stop and not token.is_punct}
