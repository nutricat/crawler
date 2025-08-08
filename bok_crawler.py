import requests
from bs4 import BeautifulSoup
import csv
import re

# The URL of the Bank of Korea press release page.
URL = "https://www.bok.or.kr/portal/singl/newsData/list.do?pageIndex=&targetDepth=3&menuNo=201263&syncMenuChekKey=1&depthSubMain=&subMainAt=&searchCnd=1&searchKwd=&depth2=200038&depth3=201263&date=&sdate=&edate=&sort=1&pageUnit=10"

# Headers to mimic a web browser, which can help avoid being blocked.
HEADERS = {
    'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36'
}

def get_press_releases():
    """
    Fetches the press release list from the Bank of Korea website.
    """
    try:
        response = requests.get(URL, headers=HEADERS)
        # Raise an exception if the request was not successful.
        response.raise_for_status()
        return response.text
    except requests.exceptions.RequestException as e:
        print(f"Error fetching the URL: {e}")
        return None

def parse_press_releases(html):
    """
    Parses the HTML to extract press release details.

    NOTE: The selectors used here are based on common patterns for news list pages.
    If the script doesn't work, you may need to inspect the webpage's HTML
    and update the selectors (e.g., the parameters of soup.select(...)).
    """
    if not html:
        return []

    soup = BeautifulSoup(html, 'html.parser')
    releases = []

    # I am assuming the list of press releases is in a 'div' with the class 'bd-list'.
    # Each item is in a 'dl' tag. This is a common structure.
    # If this doesn't work, right-click the page, select "Inspect", and find the correct tags.
    press_release_items = soup.select(".bd-list > dl")

    if not press_release_items:
        print("Could not find press release items. The website structure might have changed.")
        print("Please inspect the website and update the selectors in the script.")
        return []

    for item in press_release_items:
        try:
            # Extract the title.
            title_element = item.select_one("dt > a")
            title = title_element.get_text(strip=True) if title_element else "N/A"

            # The link to the detail page.
            detail_link = title_element['href'] if title_element else None
            if detail_link and not detail_link.startswith('http'):
                detail_link = f"https://www.bok.or.kr{detail_link}"

            # Extract date and team from the 'dd' element.
            dd_element = item.select_one("dd")
            date = "N/A"
            team = "N/A"

            if dd_element:
                spans = dd_element.select("span")
                # Assuming the order is: Date, Team, Views.
                if len(spans) >= 2:
                    date = spans[0].get_text(strip=True).replace("작성일", "").strip()
                    team = spans[1].get_text(strip=True).replace("작성팀", "").strip()

            # Get the PDF link from the detail page.
            pdf_url = get_pdf_link(detail_link)

            if pdf_url:
                releases.append({
                    'title': title,
                    'date': date,
                    'team': team,
                    'pdf_url': pdf_url
                })

        except Exception as e:
            print(f"Error parsing an item: {e}")
            continue

    return releases

def get_pdf_link(detail_url):
    """
    Visits the detail page to find the PDF attachment link.
    """
    if not detail_url:
        return None

    try:
        response = requests.get(detail_url, headers=HEADERS)
        response.raise_for_status()
        soup = BeautifulSoup(response.text, 'html.parser')

        # Find the link that contains '.pdf' in its href.
        # This is a general selector for file attachments.
        file_link = soup.select_one("a[href*='.pdf']")

        if file_link:
            pdf_href = file_link['href']
            # Make sure the URL is absolute.
            if not pdf_href.startswith('http'):
                pdf_href = f"https://www.bok.or.kr{pdf_href}"
            return pdf_href

    except requests.exceptions.RequestException as e:
        print(f"Error fetching detail page {detail_url}: {e}")

    return None

def save_to_csv(releases, filename="bok_press_releases.csv"):
    """
    Saves the extracted data to a CSV file.
    """
    if not releases:
        print("No releases to save.")
        return

    # The field names for the CSV file.
    fieldnames = ['title', 'date', 'team', 'pdf_url']

    with open(filename, 'w', newline='', encoding='utf-8-sig') as csvfile:
        writer = csv.DictWriter(csvfile, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(releases)

    print(f"Successfully saved {len(releases)} press releases to {filename}")

if __name__ == "__main__":
    print("Starting the Bank of Korea press release crawler...")
    html_content = get_press_releases()
    if html_content:
        press_releases = parse_press_releases(html_content)
        save_to_csv(press_releases)
    print("Crawler finished.")
