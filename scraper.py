import requests
from bs4 import BeautifulSoup
from urllib.parse import quote, urljoin
import re
import concurrent.futures

# Site configurations
SITES = {
    "PirateLK": {
        "url": "https://piratelk.com",
        "search_format": "https://piratelk.com/?s={query}",
        "selectors": {
            "search_results": ['h2.entry-title a', 'article a[rel="bookmark"]', 'article h2 a', '.post-title a'],
            "video_domains": ['mega.nz', 'mega.co.nz', 'userscloud', 'userdrive', 'usersdrive', 'drive.google'],
        }
    },
    "BaiscopeDownloads": {
        "url": "https://baiscopedownloads.link",
        "search_format": "https://baiscopedownloads.link/?s={query}",
        "selectors": {
            "search_results": ['h2.entry-title a', '.entry-title a', 'article a[rel="bookmark"]'],
            "video_domains": ['mega.nz', 'mega.co.nz', 'userscloud', 'userdrive', 'usersdrive', 'drive.google', 'mediafire'],
        }
    },
    "ZoomLinkHub": {
        "url": "https://zoomlinkhub.com",
        "search_format": "https://zoomlinkhub.com/?s={query}",
        "selectors": {
            "search_results": ['article h2 a', 'article h3 a', '.post-title a', 'h2.entry-title a'],
            "video_domains": ['mega.nz', 'mega.co.nz', 'userscloud', 'userdrive', 'usersdrive', 'drive.google', 'mediafire'],
        }
    }
}

HEADERS = {
    'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/119.0.0.0 Safari/537.36'
}

def clean_title(title: str) -> str:
    """Clean and normalize movie titles."""
    title = re.sub(r'[\(\[].*?[\)\]]', '', title) # Remove content in brackets
    title = re.sub(r'\s+', ' ', title).strip()
    return title

def extract_movie_links(url: str, site_name: str = None):
    """Extract stream and download links from a specific movie page."""
    try:
        response = requests.get(url, headers=HEADERS, timeout=10)
        response.raise_for_status()
        soup = BeautifulSoup(response.text, 'html.parser')
        
        stream_links = []
        download_links = []
        
        site_config = SITES.get(site_name)
        video_domains = site_config["selectors"]["video_domains"] if site_config else ['mega.nz', 'drive.google', 'mediafire']

        # Extract Subtitles
        for link in soup.find_all('a', href=True):
            href = link.get('href')
            text = link.get_text(strip=True).lower()
            if not href: continue
            
            is_sub = False
            if site_name == "ZoomLinkHub" and '/sub-download/' in href: is_sub = True
            elif site_name == "PirateLK" and 'piratelk.com/download' in href and ('sinhala' in text or 'subtitle' in text): is_sub = True
            elif site_name == "BaiscopeDownloads" and 'baiscope.lk' in href and any(kw in text for kw in ['sub', 'sinhala', 'උපසිරැසි']): is_sub = True
            
            if is_sub:
                download_links.append({"title": link.get_text(strip=True) or "Subtitle", "url": href, "type": "subtitle"})

        # Extract Video Links
        all_elements = soup.find_all(lambda tag: tag.name == 'a' or tag.has_attr('data-link'))
        for element in all_elements:
            href = element.get('data-link') or element.get('href')
            if not href: continue
            
            if any(domain in href.lower() for domain in video_domains):
                link_type = 'mega' if 'mega' in href.lower() else 'userdrive'
                if 'drive.google' in href.lower(): link_type = 'gdrive'
                elif 'mediafire' in href.lower(): link_type = 'mediafire'
                
                link_data = {"title": element.get_text(strip=True) or "Download Link", "url": href, "type": link_type}
                if 'mega' in href.lower() or 'drive.google' in href.lower():
                    stream_links.append(link_data)
                else:
                    download_links.append(link_data)
                    
        return stream_links, download_links
    except Exception:
        return [], []

def search_site(site_name: str, query: str):
    """Search a specific site for a query."""
    if site_name not in SITES: return []
    
    site_config = SITES[site_name]
    search_url = site_config["search_format"].format(query=quote(query))
    results = []
    
    try:
        response = requests.get(search_url, headers=HEADERS, timeout=10)
        response.raise_for_status()
        soup = BeautifulSoup(response.text, 'html.parser')
        
        movie_links = []
        for selector in site_config["selectors"]["search_results"]:
            links = soup.select(selector)
            for link in links:
                href = link.get('href')
                title = link.get_text(strip=True)
                if href and title and site_config["url"] in href:
                    if not re.search(r'/(category|tag|author)/', href):
                        movie_links.append({'title': title, 'url': href})
            if movie_links: break
        
        # Deduplicate
        seen_urls = set()
        for movie in movie_links:
            if movie['url'] not in seen_urls:
                seen_urls.add(movie['url'])
                streams, downloads = extract_movie_links(movie['url'], site_name)
                results.append({
                    "site": site_name,
                    "title": movie['title'],
                    "clean_title": clean_title(movie['title']),
                    "page_url": movie['url'],
                    "stream_links": streams,
                    "download_links": downloads
                })
    except Exception:
        pass
    return results

def search_all_sites(query: str):
    """Search all sites in parallel."""
    all_results = []
    with concurrent.futures.ThreadPoolExecutor(max_workers=5) as executor:
        future_to_site = {executor.submit(search_site, site, query): site for site in SITES.keys()}
        for future in concurrent.futures.as_completed(future_to_site):
            all_results.extend(future.result())
    
    # Final Deduplication
    unique_results = []
    seen = set()
    for res in all_results:
        if res['page_url'] not in seen:
            seen.add(res['page_url'])
            unique_results.append(res)
    return unique_results
