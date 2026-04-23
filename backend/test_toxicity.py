#!/usr/bin/env python3
import sys
sys.path.insert(0, '.')

def test_toxicity():
    from app import get_vulgarity_score_transformer, check_comment
    
    test_comments = [
        "This is a nice comment",
        "You are stupid",
        "I hate you so much",
        "What a beautiful day!",
        "kill yourself",
        "what the fuck",
        "so stupid"
    ]
    
    print("Testing toxicity detection:")
    for comment in test_comments:
        score = get_vulgarity_score_transformer(comment)
        result = check_comment(comment)
        print(f"'{comment}' -> Score: {score}, Status: {result['status']}")

if __name__ == '__main__':
    test_toxicity()