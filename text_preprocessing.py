import re
import collections

def cleanText(input_data, is_file=True):
    if is_file:
        # If it's a file, open and read it
        with open(input_data, 'r', encoding='utf-8') as file:
            text = file.read()
    else:
        # If it's direct text input, use the input_data directly
        text = input_data

    # Split text into sentences - Handle both Marathi (।) and English (.) punctuation
    sentences = re.split('[।.!?]+', text)
    # Clean up sentences - remove empty and very short ones
    sentences = [s.strip() for s in sentences if s.strip() and len(s.strip()) > 5]
    
    word_dict = collections.defaultdict(list)
    size = 0

    # Process each sentence
    for i, sentence in enumerate(sentences):
        # Find words in the sentence, convert to lowercase, and ignore non-word characters
        words = re.findall(r'\b\w+\b', sentence.lower())
        word_dict[i] = words
        size += len(words)

    return word_dict, sentences, size