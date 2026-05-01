from playwright.sync_api import sync_playwright
from dataclasses import dataclass, asdict, field
import pandas as pd
import argparse
import os
import sys
import random
import time


@dataclass
class Business:
    """Holds business data."""
    name: str = None
    address: str = None
    website: str = None
    phone_number: str = None
    ratings: float = None
    latitude: float = None
    longitude: float = None


@dataclass
class BusinessList:
    """Holds list of Business objects and saves to both Excel and CSV."""
    business_list: list[Business] = field(default_factory=list)
    save_at = 'output'
    
    def dataframe(self):
        """Transforms business_list to pandas dataframe."""
        return pd.json_normalize(
            (asdict(business) for business in self.business_list), sep="_"
        )

    def save_to_excel(self, filename):
        """Saves pandas dataframe to Excel (xlsx) file."""
        if not os.path.exists(self.save_at):
            os.makedirs(self.save_at)
        self.dataframe().to_excel(f"{self.save_at}/{filename}.xlsx", index=False)

    def save_to_csv(self, filename):
        """Saves pandas dataframe to CSV file."""
        if not os.path.exists(self.save_at):
            os.makedirs(self.save_at)
        self.dataframe().to_csv(f"{self.save_at}/{filename}.csv", index=False)


def extract_coordinates_from_url(url: str) -> tuple[float, float]:
    """Extracts latitude and longitude from Google Maps URL."""
    try:
        if '/@' in url:
            coordinates = url.split('/@')[-1].split('/')[0]
            return float(coordinates.split(',')[0]), float(coordinates.split(',')[1])
        else:
            raise ValueError("Coordinates not found in URL")
    except Exception as e:
        print(f"Error extracting coordinates from URL: {e}")
        return None, None


def main():
    ########
    # Input
    ########
    parser = argparse.ArgumentParser()
    parser.add_argument("-s", "--search", type=str)
    parser.add_argument("-t", "--total", type=int)
    args = parser.parse_args()

    search_list = [args.search] if args.search else []
    total = args.total if args.total else 1_000_000

    if not args.search:
        input_file_name = 'input.txt'
        input_file_path = os.path.join(os.getcwd(), input_file_name)
        if os.path.exists(input_file_path):
            with open(input_file_path, 'r') as file:
                search_list = file.readlines()
        if len(search_list) == 0:
            print('Error: You must either pass the -s search argument or add searches to input.txt')
            sys.exit()

    ###########
    # Scraping
    ###########
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=False, args=['--disable-blink-features=AutomationControlled'])
        page = browser.new_page(user_agent="Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36")

        page.goto("https://www.google.com/maps", timeout=60000)
        page.wait_for_timeout(5000)

        for search_for_index, search_for in enumerate(search_list):
            search_for = search_for.strip()
            print(f"-----\n{search_for_index} - {search_for}")

            page.locator('//input[@id="searchboxinput"]').fill(search_for)
            page.wait_for_timeout(3000)
            page.keyboard.press("Enter")
            page.wait_for_timeout(5000)

            # Scrolling logic
            previously_counted = 0
            scroll_attempts = 0
            max_scroll_attempts = 20
            while True:
                page.mouse.wheel(0, 5000)
                page.wait_for_timeout(random.randint(2000, 4000))  # Random delay

                # Force refresh results
                try:
                    page.locator('//a[contains(@href, "https://www.google.com/maps/place")]').nth(0).click()
                    page.wait_for_timeout(2000)
                except:
                    pass

                # Check "More Results" button
                more_results_button = page.locator('//button[contains(text(),"More results")]')
                if more_results_button.count() > 0:
                    more_results_button.click()
                    page.wait_for_timeout(3000)

                current_count = page.locator('//a[contains(@href, "https://www.google.com/maps/place")]').count()
                print(f"Results found: {current_count} (Requested: {total})")

                if current_count >= total or current_count == previously_counted:
                    break

                previously_counted = current_count
                scroll_attempts += 1
                if scroll_attempts >= max_scroll_attempts:
                    print("Max scroll attempts reached.")
                    break

            listings = page.locator('//a[contains(@href, "https://www.google.com/maps/place")]').all()[:total]
            business_list = BusinessList()

            # Scraping each listing
            for listing in listings:
                try:
                    listing.click()
                    page.wait_for_timeout(random.randint(3000, 5000))  # Random delay

                    business = Business()
                    business.name = listing.get_attribute('aria-label') or ""
                    
                    address_locator = page.locator('//button[@data-item-id="address"]//div[contains(@class, "fontBodyMedium")]')
                    business.address = address_locator.first.inner_text() if address_locator.count() > 0 else ""

                    website_locator = page.locator('//a[@data-item-id="authority"]//div[contains(@class, "fontBodyMedium")]')
                    business.website = website_locator.first.inner_text() if website_locator.count() > 0 else ""

                    phone_locator = page.locator('//button[contains(@data-item-id, "phone:tel:")]//div[contains(@class, "fontBodyMedium")]')
                    business.phone_number = phone_locator.first.inner_text() if phone_locator.count() > 0 else ""

                    reviews_locator = page.locator('//div[@jsaction="pane.reviewChart.moreReviews"]//div[@role="img"]')
                    business.ratings = float(
                        reviews_locator.get_attribute('aria-label').split()[0].replace(',','.').strip()
                    ) if reviews_locator.count() > 0 else 0.0

                    business.latitude, business.longitude = extract_coordinates_from_url(page.url)
                    business_list.business_list.append(business)

                except Exception as e:
                    print(f"Error occurred while scraping listing: {e}")

            #########
            # Output
            #########
            filename = f"google_maps_data_{search_for.replace(' ', '_')}"
            business_list.save_to_excel(filename)
            business_list.save_to_csv(filename)

        browser.close()


if __name__ == "__main__":
    main()
