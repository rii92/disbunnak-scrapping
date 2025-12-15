import asyncio
import csv
import os
from bs4 import BeautifulSoup
from playwright.async_api import async_playwright

# Path to your CSV file
file_path = 'data/data.csv'

# Define the path to the CSV file and set the headers
async def append_data_to_csv(file_path, records):
    # Create directory if it doesn't exist
    os.makedirs(os.path.dirname(file_path) or '.', exist_ok=True)
    
    # Check if the file exists
    file_exists = os.path.exists(file_path)
    
    try:
        with open(file_path, 'a', newline='', encoding='utf-8') as csvfile:
            if records:
                # Write headers if file doesn't exist
                if not file_exists:
                    fieldnames = records[0].keys()
                    writer = csv.DictWriter(csvfile, fieldnames=fieldnames, delimiter=';')
                    writer.writeheader()
                
                # Write records
                fieldnames = records[0].keys()
                writer = csv.DictWriter(csvfile, fieldnames=fieldnames, delimiter=';')
                writer.writerows(records)
                
                print('Data appended to CSV successfully')
    except Exception as err:
        print(f'Error appending data to CSV: {err}')

async def auto_scroll(page):
    """Scroll to the bottom of the scrollable area"""
    await page.evaluate("""
        async () => {
            // Element Scrollable Area (List of Location)
            const wrapper = document.querySelector('div[role="feed"]');
            
            if (!wrapper) return;
            
            await new Promise((resolve) => {
                let totalHeight = 0;
                let distance = 1000;
                let scrollDelay = 10000;
                
                let timer = setInterval(async () => {
                    let scrollHeightBefore = wrapper.scrollHeight;
                    wrapper.scrollBy(0, distance);
                    totalHeight += distance;
                    
                    if (totalHeight >= scrollHeightBefore) {
                        // Reset totalHeight
                        totalHeight = 0;
                        
                        // Wait for 10 seconds
                        await new Promise((resolve) => setTimeout(resolve, scrollDelay));
                        
                        // Calculate scrollHeight after waiting
                        let scrollHeightAfter = wrapper.scrollHeight;
                        
                        // If no more, stop scrolling
                        if (scrollHeightAfter <= scrollHeightBefore) {
                            clearInterval(timer);
                            resolve();
                        }
                    }
                }, 200);
            });
        }
    """)

async def get_google_maps_data(query):
    
    async with async_playwright() as p:
        # Launch browser (headless=False to show the window)
        browser = await p.chromium.launch(headless=False)
        page = await browser.new_page()
        
        try:
            # Go to the Google Maps page
            await page.goto(f"https://www.google.com/maps/search/{query.replace(' ', '+')}")
            
            # Wait for the page to load
            await page.wait_for_timeout(5000)
            
            # Scroll to load all results
            await auto_scroll(page)
            
            # Get the page content
            html = await page.content()
            
            # Parse HTML with BeautifulSoup
            soup = BeautifulSoup(html, 'html.parser')
            
            # Take all <a> parent where <a> href includes /maps/place/
            a_tags = soup.find_all('a')
            parents = []
            
            for a_tag in a_tags:
                href = a_tag.get('href', '')
                if href and '/maps/place/' in href:
                    parents.append(a_tag.parent)
            
            business = []
            
            for parent in parents:
                try:
                    # Get Google Maps URL
                    google_url = parent.find('a').get('href', '') if parent.find('a') else ''
                    
                    # Get website URL
                    website_link = parent.find('a', {'data-value': 'Situs Web'})
                    website = website_link.get('href', '') if website_link else ''
                    
                    # Get name
                    name_div = parent.find('div', class_='fontHeadlineSmall')
                    name = name_div.get_text() if name_div else ''
                    
                    # Get rating text
                    rating_span = parent.find('span', class_='fontBodyMedium')
                    if rating_span:
                        rating_element = rating_span.find('span')
                        ratingText = rating_element.get('aria-label', '') if rating_element else ''
                    else:
                        ratingText = ''
                    
                    # Get body information
                    body_div = parent.find('div', class_='fontBodyMedium')
                    if body_div:
                        children = body_div.find_all(recursive=False)
                        if len(children) > 0:
                            last_child = children[-1]
                            last_child_children = last_child.find_all(recursive=False)
                            
                            if len(last_child_children) > 0:
                                first_of_last_text = last_child_children[0].get_text('·')
                                last_of_last_text = last_child_children[-1].get_text('·')
                                
                                category_text = first_of_last_text.split('·')[0].strip() if len(first_of_last_text.split('·')) > 0 else ''
                                address_text = first_of_last_text.split('·')[1].strip() if len(first_of_last_text.split('·')) > 1 else ''
                                phone_text = last_of_last_text.split('·')[1].strip() if len(last_of_last_text.split('·')) > 1 else ''
                            else:
                                category_text = ''
                                address_text = ''
                                phone_text = ''
                        else:
                            category_text = ''
                            address_text = ''
                            phone_text = ''
                    else:
                        category_text = ''
                        address_text = ''
                        phone_text = ''
                    
                    business.append({
                        'name': name,
                        'website': website,
                        'category': category_text,
                        'address': address_text,
                        'phone': phone_text,
                        'googleUrl': google_url,
                        'ratingText': ratingText,
                    })
                except Exception as e:
                    print(f'Error parsing business data: {e}')
                    continue
            
            await append_data_to_csv(file_path, business)
            print(business)
            return business
            
        except Exception as error:
            print("Something went wrong!")
            print(str(error))
        finally:
            await browser.close()

# Run the async function
if __name__ == "__main__":
    # Read keywords from file
    keywords_file = 'keywords.txt'
    
    try:
        with open(keywords_file, 'r', encoding='utf-8') as f:
            keywords = [line.strip() for line in f if line.strip()]
    except FileNotFoundError:
        # Fallback to default keywords if file not found
        keywords = [
            "sd di kabupaten sanggau",
            "smp di kabupaten sanggau",
            "sma di kabupaten sanggau",
        ]
    
    # Run for each keyword
    for keyword in keywords:
        print(f"\n{'='*60}")
        print(f"Searching for: {keyword}")
        print(f"{'='*60}\n")
        asyncio.run(get_google_maps_data(keyword))