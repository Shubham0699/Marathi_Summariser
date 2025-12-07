import numpy as np
import networkx as nx
from sklearn.metrics.pairwise import cosine_similarity
from sklearn.feature_extraction.text import CountVectorizer
from sklearn.preprocessing import normalize
import io
import re

def calculate_sentence_scores(sentences):
    if len(sentences) == 0:
        return {}
    
    vectorizer = CountVectorizer()
    try:
        X = vectorizer.fit_transform(sentences)
        X = normalize(X)
        similarity_matrix = cosine_similarity(X)
        nx_graph = nx.from_numpy_array(similarity_matrix)
        scores = nx.pagerank(nx_graph)
        return scores
    except:
        return {i: 1.0 for i in range(len(sentences))}

def text_rank_summary(text, num_sentences=3):
    # Split on Marathi and English sentence endings
    sentences = re.split('[।.!?\n]+', text)
    sentences = [s.strip() for s in sentences if s.strip() and len(s.strip()) > 5]
    
    if len(sentences) == 0:
        return ""
    
    sentence_scores = calculate_sentence_scores(sentences)
    ranked_sentences = sorted(
        ((sentence_scores[i], sentence) for i, sentence in enumerate(sentences)), 
        reverse=True
    )
    
    # Get top N sentences
    top_sentences = ranked_sentences[:min(num_sentences, len(ranked_sentences))]
    
    # Sort by original order
    summary = " ".join([sentence for score, sentence in sorted(top_sentences, key=lambda x: sentences.index(x[1]))])
    return summary