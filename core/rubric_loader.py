import pandas as pd
import re
import logging

# Configure logging
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

class RubricLoader:
    def __init__(self, filepath):
        self.filepath = filepath
        self.rubric_data = {}
        
    def load(self):
        """
        Loads the rubric from the Excel file and parses it into a structured format.
        """
        try:
            self.df = pd.read_excel(self.filepath, header=None)
        except Exception as e:
            raise Exception(f"Failed to load rubric file: {e}")

        # 1. Extract Weights (Approx Rows 14-21)
        # Structure: Col 1 (Criteria), Col 4 (Weight) - 0-indexed
        weights = {}
        # We'll look for known keys in Column 1
        known_criteria = {
            "Content & Structure": "content_structure",
            "Speech Rate": "speech_rate",
            "Language & Grammar": "language_grammar",
            "Clarity": "clarity",
            "Engagement": "engagement"
        }
        
        for i in range(13, 23): # Scan relevant rows
            row = self.df.iloc[i]
            criteria_name = row[1]
            if isinstance(criteria_name, str):
                criteria_name = criteria_name.strip()
                # Handle potential trailing spaces or slight mismatches
                for key, code in known_criteria.items():
                    if key in criteria_name:
                        # Weight is usually in column 4 (index 4), but sometimes 3?
                        # Based on inspection: Row 14 has weight 40 in col 4. Row 17 has 10 in col 4.
                        # Let's try col 4 first, then 3.
                        weight = row[4] if pd.notna(row[4]) else row[3]
                        if pd.notna(weight):
                            weights[code] = float(weight)
        
        self.rubric_data['weights'] = weights

        # 2. Extract Scoring Rules (Rows 26+)
        # We will extract specific sections based on row indices observed in inspection
        # or by searching for the criteria name in Col 1 again.
        
        rules = {}
        
        # Speech Rate Rules (Rows 34-38)
        speech_rate_rules = []
        for i in range(34, 39):
            row = self.df.iloc[i]
            label = row[3] # "Too Fast", etc.
            range_text = row[4] # ">161 WPM"
            score = row[5]
            if pd.notna(label) and pd.notna(range_text) and pd.notna(score):
                min_val, max_val = self._parse_range(range_text)
                speech_rate_rules.append({
                    "label": label,
                    "min": min_val,
                    "max": max_val,
                    "score": float(score)
                })
        rules['speech_rate'] = speech_rate_rules

        # Grammar Rules (Rows 39-43)
        grammar_rules = []
        for i in range(39, 44):
            row = self.df.iloc[i]
            # Range is in col 4 ("0.7 to 0.89")
            range_text = row[4]
            score = row[5]
            if pd.notna(range_text) and pd.notna(score):
                min_val, max_val = self._parse_range(range_text)
                grammar_rules.append({
                    "min": min_val,
                    "max": max_val,
                    "score": float(score)
                })
        rules['grammar'] = grammar_rules

        # Clarity / Fillers (Rows 49-53)
        clarity_rules = []
        for i in range(49, 54):
            row = self.df.iloc[i]
            range_text = row[4] # "0 to 3"
            score = row[5]
            if pd.notna(range_text) and pd.notna(score):
                 min_val, max_val = self._parse_range(range_text)
                 clarity_rules.append({
                     "min": min_val,
                     "max": max_val,
                     "score": float(score)
                 })
        rules['clarity'] = clarity_rules
        
        # Engagement / Sentiment (Rows 54-58)
        engagement_rules = []
        for i in range(54, 59):
            row = self.df.iloc[i]
            range_text = row[4]
            score = row[5]
            if pd.notna(range_text) and pd.notna(score):
                 min_val, max_val = self._parse_range(range_text)
                 engagement_rules.append({
                     "min": min_val,
                     "max": max_val,
                     "score": float(score)
                 })
        rules['engagement'] = engagement_rules

        # Keywords (Rows 30-31)
        # Row 30: Must Have
        # Row 31: Good to have
        keywords = {
            "must_have": [],
            "good_to_have": []
        }
        
        row_must = self.df.iloc[30]
        if pd.notna(row_must[4]):
            # Split by comma or newline
            raw = str(row_must[4])
            # Cleaning: remove newlines, split by comma
            items = [x.strip() for x in re.split(r'[,\n]', raw) if x.strip()]
            keywords["must_have"] = items
            keywords["must_have_score"] = float(row_must[5]) # 20
        
        row_good = self.df.iloc[31]
        if pd.notna(row_good[4]):
            raw = str(row_good[4])
            items = [x.strip() for x in re.split(r'[,\n]', raw) if x.strip()]
            keywords["good_to_have"] = items
            keywords["good_to_have_score"] = float(row_good[5]) # 10

        rules['keywords'] = keywords

        self.rubric_data['rules'] = rules
        return self.rubric_data

    def validate_rubric(self):
        """
        Validates that the loaded dataframe has the expected structure.
        """
        if self.df is None or self.df.empty:
            raise ValueError("Rubric dataframe is empty.")
        
        # Check minimal dimensions based on the rows/cols accessed in load()
        # For example, the highest row accessed is 58, highest col is 5.
        # Let's set a reasonable minimum.
        min_rows = 60 # To cover up to row 58 (index 58)
        min_cols = 6  # To cover up to col 5 (index 5)
        
        if self.df.shape[0] < min_rows or self.df.shape[1] < min_cols:
             raise ValueError(f"Rubric file is too small. Expected at least {min_rows} rows and {min_cols} columns, got {self.df.shape[0]} rows and {self.df.shape[1]} columns.")
        
        logger.info("Rubric file structure validated successfully.")

    def _parse_range(self, text):
        """
        Helper to parse ranges like ">161", "141 - 160", "< 80"
        """
        text = str(text).lower().replace('wpm', '').strip()
        if '>' in text:
            val = float(re.findall(r"[\d\.]+", text)[0])
            return val, 9999
        elif '<' in text:
            val = float(re.findall(r"[\d\.]+", text)[0])
            return 0, val
        elif '-' in text:
            parts = text.split('-')
            return float(parts[0]), float(parts[1])
        elif 'to' in text:
            parts = text.split('to')
            return float(parts[0]), float(parts[1])
        return 0, 0

if __name__ == "__main__":
    loader = RubricLoader("rubric/Case study for interns.xlsx")
    data = loader.load()
    import json
    print(json.dumps(data, indent=2))
