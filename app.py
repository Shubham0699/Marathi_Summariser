import streamlit as st
import collections
import math
import networkx as nx
import operator
import PyPDF2
import docx
from pdf2docx import Converter
from text_preprocessing import cleanText
import tempfile
import os

# Page config
st.set_page_config(
    page_title="Marathi Text Summarizer",
    page_icon="🇮🇳",
    layout="wide"
)

# Function to extract text from PDF files
def extract_text_from_pdf(pdf_file):
    pdf_reader = PyPDF2.PdfReader(pdf_file)
    text = ""
    for page in range(len(pdf_reader.pages)):
        text += pdf_reader.pages[page].extract_text() or ""
    return text

# Function to extract text from DOCX files
def extract_text_from_docx(docx_file_path):
    doc = docx.Document(docx_file_path)
    text = "\n".join([para.text for para in doc.paragraphs if para.text])
    return text

# Function to convert PDF to DOCX and extract text
def convert_pdf_to_docx_and_extract_text(pdf_file):
    with tempfile.NamedTemporaryFile(delete=False, suffix=".pdf") as temp_pdf:
        temp_pdf.write(pdf_file.read())
        temp_pdf_path = temp_pdf.name

    docx_file_path = "temp.docx"
    cv = Converter(temp_pdf_path)
    cv.convert(docx_file_path, start=0, end=None)
    cv.close()

    text = extract_text_from_docx(docx_file_path)
    
    try:
        os.unlink(temp_pdf_path)
        if os.path.exists(docx_file_path):
            os.unlink(docx_file_path)
    except:
        pass
    
    return text

# Function to handle file extraction based on type
def extract_text_from_file(uploaded_file, file_type):
    if file_type == "txt":
        return uploaded_file.getvalue().decode("utf-8")
    elif file_type == "pdf":
        return convert_pdf_to_docx_and_extract_text(uploaded_file)
    elif file_type == "docx":
        with tempfile.NamedTemporaryFile(delete=False, suffix=".docx") as tmp_file:
            tmp_file.write(uploaded_file.read())
            tmp_path = tmp_file.name
        text = extract_text_from_docx(tmp_path)
        try:
            os.unlink(tmp_path)
        except:
            pass
        return text
    else:
        return None

def calculate_word_scores(word_dict, size):
    window = 3
    nodeHash = {}
    word_score = collections.defaultdict(dict)
    count = 0

    for i in word_dict.keys():
        for j in range(0, len(word_dict[i])):
            count += 1
            position = float(count) / (float(size) + 1.0)
            word_score[i][j] = 1.0 / (math.pi * math.sqrt(position * (1 - position)))
            word = word_dict[i][j]
            if word in nodeHash:
                if nodeHash[word] < word_score[i][j]:
                    nodeHash[word] = word_score[i][j]
            else:
                nodeHash[word] = word_score[i][j]

    return word_score, nodeHash

def build_graph(word_dict, nodeHash, window):
    graph = nx.Graph()
    graph.add_nodes_from(nodeHash.keys())

    for i in word_dict.keys():
        for j in range(0, len(word_dict[i])):
            current_word = word_dict[i][j]
            next_words = word_dict[i][j + 1:j + window]
            for word in next_words:
                graph.add_edge(current_word, word, weight=(nodeHash[current_word] + nodeHash[word]) / 2)

    return graph

def text_rank_summary(sentences, word_dict, textRank, keyphrases, numberofSentences):
    sentenceScore = {}

    for i in word_dict.keys():
        position = float(i + 1) / (float(len(sentences)) + 1.0)
        positionalFeatureWeight = 1.0 / (math.pi * math.sqrt(position * (1.0 - position)))
        sumKeyPhrases = 0.0

        for keyphrase in keyphrases:
            if keyphrase in word_dict[i]:
                sumKeyPhrases += textRank[keyphrase]

        sentenceScore[i] = sumKeyPhrases * positionalFeatureWeight

    sSentenceScores = sorted(sentenceScore.items(), key=operator.itemgetter(1), reverse=True)[:numberofSentences]
    sSentenceScores = sorted(sSentenceScores, key=operator.itemgetter(0), reverse=False)

    summary = [sentences[s[0]] for s in sSentenceScores]
    return summary

# Streamlit app starts here
st.title("🇮🇳 Marathi Text Summarization Tool")
st.markdown("**Advanced NLP-based Text Summarizer using TextRank Algorithm**")

# Sidebar for settings
st.sidebar.header("⚙️ Settings")

compression_ratio = st.sidebar.slider(
    "Summary Length (%)", 
    min_value=20, 
    max_value=70, 
    value=40, 
    step=5,
    help="Lower = shorter summary, Higher = longer summary"
)

show_comparison = st.sidebar.checkbox(
    "📊 Show Side-by-Side Comparison",
    value=False,
    help="Display original text alongside summary"
)

st.sidebar.markdown("---")
st.sidebar.markdown("### 📚 About")
st.sidebar.info(
    "This tool uses **TextRank algorithm** for extractive summarization with:\n\n"
    "✅ Position-based Scoring\n\n"
    "✅ Graph-based Analysis\n\n"
    "✅ Automatic Compression"
)

# Main content
uploaded_files = st.file_uploader(
    "📁 Upload Files (Max 3)", 
    type=["txt", "pdf", "docx"], 
    accept_multiple_files=True,
    help="Supported formats: TXT, PDF, DOCX"
)

input_text = st.text_area(
    "✍️ Or Enter Marathi Text Directly", 
    height=200,
    placeholder="तुमचा मराठी मजकूर येथे टाका..."
)

submit_button = st.button("🚀 Generate Summary", type="primary")

def summarize_text(text):
    """Generate summary with statistics"""
    word_dict, sentences, size = cleanText(text, is_file=False)
    
    if size == 0 or len(sentences) == 0:
        return [], 0, 0, 0
    
    word_score, nodeHash = calculate_word_scores(word_dict, size)
    graph = build_graph(word_dict, nodeHash, window=3)
    
    if len(graph.nodes()) == 0:
        return sentences[:2], len(text.split()), len(' '.join(sentences[:2]).split()), 100.0
    
    textRank = nx.pagerank(graph, weight='weight')
    n = int(math.ceil(min(0.1 * size, 7 * math.log(size))))
    keyphrases = sorted(textRank, key=textRank.get, reverse=True)[:n]

    # Calculate number of sentences based on compression ratio
    num_sentences = max(2, int(len(sentences) * (compression_ratio / 100.0)))
    summary = text_rank_summary(sentences, word_dict, textRank, keyphrases, numberofSentences=num_sentences)
    
    original_words = len(text.split())
    summary_words = len(' '.join(summary).split())
    actual_compression = (summary_words / original_words * 100) if original_words > 0 else 0
    
    return summary, original_words, summary_words, actual_compression

# Process uploaded files
if uploaded_files:
    if len(uploaded_files) > 3:
        st.error("⚠️ Maximum 3 files allowed")
    else:
        for idx, uploaded_file in enumerate(uploaded_files, start=1):
            with st.expander(f"📄 File {idx}: {uploaded_file.name}", expanded=True):
                file_type = uploaded_file.name.split('.')[-1]
                
                with st.spinner(f"Processing {uploaded_file.name}..."):
                    text = extract_text_from_file(uploaded_file, file_type)
                
                if text and text.strip():
                    summary, orig_words, summ_words, compression = summarize_text(text)
                    
                    if summary:
                        col1, col2, col3 = st.columns(3)
                        with col1:
                            st.metric("📝 Original Words", orig_words)
                        with col2:
                            st.metric("✂️ Summary Words", summ_words)
                        with col3:
                            st.metric("📊 Compression", f"{compression:.1f}%")
                        
                        if show_comparison:
                            col_left, col_right = st.columns(2)
                            with col_left:
                                st.markdown("### 📄 Original Text")
                                st.text_area("", text, height=300, key=f"orig_{idx}", label_visibility="collapsed")
                            with col_right:
                                st.markdown("### 📝 Summary")
                                summary_text = "\n\n".join([f"• {s}" for s in summary])
                                st.text_area("", summary_text, height=300, key=f"summ_{idx}", label_visibility="collapsed")
                        else:
                            st.markdown("### 📝 Summary")
                            for sentence in summary:
                                st.write("• " + sentence)
                    else:
                        st.warning("Could not generate summary")
                else:
                    st.error(f"❌ Could not extract text from {uploaded_file.name}")

# Process text input
elif input_text and submit_button:
    with st.spinner("Generating summary..."):
        summary, orig_words, summ_words, compression = summarize_text(input_text)
    
    if summary:
        st.success("✅ Summary generated successfully!")
        
        col1, col2, col3 = st.columns(3)
        with col1:
            st.metric("📝 Original Words", orig_words)
        with col2:
            st.metric("✂️ Summary Words", summ_words)
        with col3:
            st.metric("📊 Compression", f"{compression:.1f}%")
        
        if show_comparison:
            col_left, col_right = st.columns(2)
            with col_left:
                st.markdown("### 📄 Original Text")
                st.text_area("", input_text, height=300, key="orig_input", label_visibility="collapsed")
            with col_right:
                st.markdown("### 📝 Summary")
                summary_text = "\n\n".join([f"• {s}" for s in summary])
                st.text_area("", summary_text, height=300, key="summ_input", label_visibility="collapsed")
        else:
            st.markdown("### 📝 Summary")
            for sentence in summary:
                st.write("• " + sentence)
        
        # Download button
        summary_download = "\n".join(summary)
        st.download_button(
            label="⬇️ Download Summary",
            data=summary_download,
            file_name="marathi_summary.txt",
            mime="text/plain"
        )
    else:
        st.error("❌ Could not generate summary. Please check your input.")

elif submit_button:
    st.warning("⚠️ Please enter text or upload a file first!")

# Footer
st.markdown("---")
st.markdown("*Developed as B.Tech Final Year Project - Marathi Text Summarization*")