import requests
from bs4 import BeautifulSoup

# Function to scrape the content of a news article
def scrape_article(url):
    try:
        response = requests.get(url)
        response.raise_for_status()  # Check if the request was successful
    except requests.exceptions.RequestException as e:
        print(f"Error fetching the URL: {e}")
        return None
    
    soup = BeautifulSoup(response.content, 'html.parser')

    # Try to find the main content of the article
    article_content = []

    # Common tags used in news articles
    possible_selectors = [
        'article',          # Main article tag
        'div.article-body', # Div with class article-body
        'div.entry-content',# Div with class entry-content
        'div.post-content', # Div with class post-content
        'div.story-body',   # Div with class story-body
        'div.content',      # Div with class content
        'div#main-content', # Div with id main-content
    ]

    for selector in possible_selectors:
        elements = soup.select(selector)
        if elements:
            for element in elements:
                paragraphs = element.find_all('p')
                for paragraph in paragraphs:
                    text = paragraph.get_text(strip=True)
                    if text:
                        article_content.append(text)
            if article_content:
                break
    
    # Fallback to finding all <p> tags if no specific selector matched
    if not article_content:
        paragraphs = soup.find_all('p')
        for paragraph in paragraphs:
            text = paragraph.get_text(strip=True)
            if text:
                article_content.append(text)

    return '\n'.join(article_content)

# URL of the news article you want to scrape
url = 'https://marathi.abplive.com/business/gold-and-silver-price-increase-know-how-much-the-price-in-which-city-business-gold-silver-news-mcx-1288567'

# Scrape the article content
article_content = scrape_article(url)

# Save the article content to a text file
if article_content:
    with open('news_article.txt', 'w', encoding='utf-8') as file:
        file.write(article_content)
    print("Article content saved to 'news_article.txt'")
else:
    print("No content was found to save.")
