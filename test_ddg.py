from duckduckgo_search import DDGS
try:
    with DDGS() as ddgs:
        print("DuckDuckGo library is installed and working.")
except Exception as e:
    print(f"Error: {e}")
