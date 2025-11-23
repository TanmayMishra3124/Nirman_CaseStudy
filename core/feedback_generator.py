class FeedbackGenerator:
    def generate(self, evaluation):
        """
        Generates qualitative feedback based on the evaluation result.
        """
        breakdown = evaluation['breakdown']
        feedback = {}
        
        # 1. Speech Rate
        sr = breakdown['speech_rate']
        if sr['score'] == sr['max_score']:
            feedback['speech_rate'] = "Great pacing! Your speech rate is ideal for clarity."
        elif "Fast" in sr['label']:
            feedback['speech_rate'] = "You are speaking a bit fast. Try to slow down to ensure your audience catches every detail."
        elif "Slow" in sr['label']:
            feedback['speech_rate'] = "Your pace is a bit slow. Try to keep the energy up to maintain engagement."
        else:
            feedback['speech_rate'] = f"Your speech rate is {sr['wpm']} WPM. Aim for 111-140 WPM."

        # 2. Clarity
        cl = breakdown['clarity']
        if cl['score'] >= cl['max_score'] * 0.8:
            feedback['clarity'] = "Excellent clarity! You used very few filler words."
        else:
            fillers = ", ".join(list(set(cl['fillers_found']))[:3])
            feedback['clarity'] = f"Watch out for filler words. We detected '{fillers}'. Pausing is better than saying 'um' or 'uh'."

        # 3. Engagement
        en = breakdown['engagement']
        if en['score'] >= en['max_score'] * 0.8:
            feedback['engagement'] = "Your tone is positive and engaging!"
        else:
            feedback['engagement'] = "Try to use more positive and enthusiastic language to show your confidence."

        # 4. Grammar
        lg = breakdown['language_grammar']
        if lg['score'] >= lg['max_score'] * 0.8:
            feedback['language_grammar'] = "Your grammar and vocabulary usage are strong."
        else:
            feedback['language_grammar'] = "Review your sentence structure. Simple, short sentences can help avoid grammatical slips."

        # 5. Content
        cs = breakdown['content_structure']
        missing_must = cs.get('missing_must', [])
        
        # Map rubric keys to display names
        display_map = {
            "name": "Name",
            "age": "Age",
            "school/class": "School/Class",
            "family": "Family",
            "hobies/interest/ what they like to do in free time.": "Hobbies"
        }
        
        missing_display = [display_map.get(k.lower(), k) for k in missing_must]
        
        if cs['score'] >= cs['max_score'] * 0.9:
            feedback['content_structure'] = "Perfect content coverage! You included all the key elements."
        elif missing_display:
            feedback['content_structure'] = f"Don't forget to mention: {', '.join(missing_display)}."
        else:
            feedback['content_structure'] = "Good start. Consider adding more details about your goals or unique facts to stand out."

        return feedback
