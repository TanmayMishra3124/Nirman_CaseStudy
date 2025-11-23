from core.rubric_loader import RubricLoader
from core.text_processing import TextProcessing
from core.scoring_engine import ScoringEngine
from core.feedback_generator import FeedbackGenerator

def test_pipeline():
    print("1. Loading Rubric...")
    loader = RubricLoader("rubric/Case study for interns.xlsx")
    rubric_data = loader.load()
    print("   Weights loaded:", list(rubric_data['weights'].keys()))
    
    print("\n2. Processing Text...")
    transcript = """Hello everyone, myself Muskan, studying in class 8th B section from Christ Public School. 
I am 13 years old. I live with my family. There are 3 people in my family, me, my mother and my father.
One special thing about my family is that they are very kind hearted to everyone and soft spoken. One thing I really enjoy is play, playing cricket and taking wickets.
A fun fact about me is that I see in mirror and talk by myself. One thing people don't know about me is that I once stole a toy from one of my cousin.
 My favorite subject is science because it is very interesting. Through science I can explore the whole world and make the discoveries and improve the lives of others. 
Thank you for listening."""
    duration = 60 # seconds (approximate for ~130 words)
    
    tp = TextProcessing()
    stats = tp.process(transcript)
    print(f"   Words: {stats['word_count']}, Fillers: {stats['filler_count']}")
    
    print("\n3. Scoring...")
    engine = ScoringEngine(rubric_data)
    evaluation = engine.evaluate(stats, duration)
    print(f"   Total Score: {evaluation['total_score']}")
    print("   Breakdown:", evaluation['breakdown'].keys())
    print("   Found Must:", evaluation['breakdown']['content_structure']['found_must'])
    print("   Found Good:", evaluation['breakdown']['content_structure']['found_good'])
    print("   Found Good Scores:", evaluation['breakdown']['content_structure'].get('found_good_scores', {}))
    
    print("\n4. Generating Feedback...")
    gen = FeedbackGenerator()
    feedback = gen.generate(evaluation)
    for k, v in feedback.items():
        print(f"   {k}: {v}")

if __name__ == "__main__":
    test_pipeline()
