import os
import csv
import time
import pytz
import requests
from PIL import Image
from io import BytesIO
from datetime import datetime
from bs4 import BeautifulSoup
from logger import setup_logging


from shopifyAPi import Shopify


class TraderJoeScraper:
    logger = setup_logging()
    SCRAPE_DATE_TIME = datetime.now(tz=pytz.utc).strftime("%d%m%Y_%H%M")
    SCRAPE_CATEGORIES = ["Food", "Beverages", "Flowers & Plants", "Everything Else"]

    PAYLOADS = {
        "operationName": "SearchProducts",
        "query": """
            query SearchProducts($categoryId: String, $currentPage: Int, $pageSize: Int,
             $storeCode: String = "TJ", $availability: String = "1", $published: String = "1") {
                products(
                    filter: {store_code: {eq: $storeCode}, published: {eq: $published},
                     availability: {match: $availability}, category_id: {eq: $categoryId}}
                    currentPage: $currentPage
                    pageSize: $pageSize
                ) {
                    items {
                        sku
                        item_title
                        category_hierarchy {
                            id
                            name
                            __typename
                        }
                        item_story_marketing
                        url_key
                        availability 
                        primary_image
                        context_image
                        other_images
                        sales_size
                        sales_uom_description
                        price_range {
                            minimum_price {
                                final_price {
                                    currency
                                    value
                                    __typename
                                }
                                __typename
                            }
                            __typename
                        }
                        retail_price
                        fun_tags
                        item_characteristics
                        ingredients {
                            display_sequence
                            ingredient
                        }
                        allergens {
                            display_sequence
                            ingredient
                            __typename
                        }
                        nutrition {
                            display_sequence
                            panel_id
                            panel_title
                            serving_size
                            calories_per_serving
                            servings_per_container
                            details {
                                display_seq
                                nutritional_item
                                amount
                                percent_dv
                            }
                        }
                        __typename
                    }
                    total_count
                    pageInfo: page_info {
                        currentPage: current_page
                        totalPages: total_pages
                        __typename
                    }
                    __typename
                }
            }
        """,
        "variables": {
            "storeCode": "TJ",
            "availability": "1",
            "published": "1",
            "categoryId": "",
            "currentPage": 1,
            "pageSize": 15,
        },
    }

    HEADERS = {
        "user-agent": "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/140.0.0.0 Safari/537.36",
    }
    IMAGE_HEADERS = {
        "user-agent": "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/138.0.0.0 Safari/537.36",
        "Accept": "image/avif,image/webp,image/apng,image/svg+xml,image/*,*/*;q=0.8",
        "Referer": "https://www.traderjoes.com/",
        "Accept-Language": "en-US,en;q=0.9",
        "Connection": "keep-alive",
    }

    def __init__(self):
        self.base_url = "https://www.traderjoes.com"
        self.search_api_url = "https://www.traderjoes.com/api/graphql"
        self.shopify_api = Shopify()

    def run(self):
        try:
            self.logger.info(
                "-----------Start Scraping products from Trader Joes!-------------"
            )
            self.logger.info("Sending Request to API to get Category ID'S")
            response = requests.post(
                self.search_api_url,
                json={
                    "query": """
                    query categoryList($ids: [String]) {
                        categoryList(filters: {ids: {in: $ids}}) {
                            id
                            name
                            level
                            product_count
                            url_key
                        }
                    }
                """,
                    "variables": {},
                },
                headers=self.HEADERS,
            )

            if response.status_code == 200:
                json_data = response.json()
                categories = json_data.get("data", {}).get("categoryList", [])
                for category in categories:
                    category_name = category.get("name")
                    if category_name in self.SCRAPE_CATEGORIES:
                        category_id = category.get("id")
                        self.logger.info(f"CategoryID is :{category_id}")
                        self.scrape_category(category_id, category_name)
            else:
                self.logger.error(
                    f"Failed to fetch categories. HTTP Status Code: {response.status_code}"
                )

        except requests.exceptions.RequestException as e:
            self.logger.error(f"Request failed in 'run' method: {str(e)}")

    def scrape_category(self, category_id, category_name):
        """
        Scrapes complete product data for a given category.
        :param category_id:
        :param category_name:
        :return:
        """
        try:
            self.PAYLOADS["variables"]["categoryId"] = category_id
            self.logger.info(
                f"Sending request to get total count of the products of Category: {category_id}"
            )
            response = requests.post(
                self.search_api_url, json=self.PAYLOADS, headers=self.HEADERS
            )

            if response.status_code == 200:
                json_data = response.json()
                total_count = (
                    json_data.get("data", {}).get("products", {}).get("total_count")
                )
                self.logger.info(
                    f"Total Products for {category_name} category: {total_count}"
                )
                self.logger.info("Total products are greater than 1000")
                self.logger.info(
                    "Max Records we can get in a single request is 1000. So we have to split records in different requests."
                )
                time.sleep(1)

                requests_count = 0
                max_records_limit = 1000
                current_page = 1
                if total_count > 1000:
                    while True:
                        requests_count += 1

                        remaining_records = 0

                        page_size = 5
                        if requests_count > 1:
                            current_page += 1
                            self.PAYLOADS["variables"]["currentPage"] = current_page
                            remaining_records = total_count - max_records_limit
                            self.logger.info(
                                f"Remaining records are: {remaining_records}"
                            )
                            if remaining_records < 1000:
                                page_size = remaining_records
                            else:
                                page_size = max_records_limit

                        self.PAYLOADS["variables"]["pageSize"] = page_size
                        complete_response = requests.post(
                            self.search_api_url,
                            json=self.PAYLOADS,
                            headers=self.HEADERS,
                        )

                        if complete_response.status_code == 200:
                            complete_categories = complete_response.json()
                            self.logger.info(
                                f"Sended request to scrape records: {page_size}"
                            )
                            self.parse(complete_categories, category_name)
                        else:
                            self.logger.error(
                                f"Failed to retrieve complete product data for category '{category_name}'"
                            )
                        if remaining_records != 0 and remaining_records < 1000:
                            break
                else:
                    self.PAYLOADS["variables"]["pageSize"] = total_count
                    self.logger.info(
                        f"Sending request to retrieve complete {total_count} products in a single request."
                    )
                    complete_response = requests.post(
                        self.search_api_url, json=self.PAYLOADS, headers=self.HEADERS
                    )

                    if complete_response.status_code == 200:
                        complete_categories = complete_response.json()
                        self.parse(complete_categories, category_name)
                    else:
                        self.logger.error(
                            f"Failed to retrieve complete product data for category '{category_name}'"
                        )
            else:
                self.logger.error(
                    f"Failed to scrape category '{category_name}'.Check if the category ID is valid."
                    f"HTTP Status Code: {response.status_code}"
                )

        except requests.exceptions.RequestException as e:
            self.logger.error(
                f"Request failed in 'scrape_category' method for category '{category_name}': {str(e)}"
            )

    def parse(self, complete_categories, category_name):
        """
        Parsing complete product data.
        :param complete_categories:
        :return:
        """
        try:
            product_info = (
                complete_categories.get("data", {}).get("products", {}).get("items", [])
            )
            if not product_info:
                self.logger.warning(
                    "No products found in the response. Please verify the request or check the category."
                )
                return

            scraped_data = [self.extract_product_data(item) for item in product_info]
            self.logger.info(
                f"Successfully Scraped Complete Data Of Category: {category_name}"
            )
            self.logger.info(
                f"Sending complete Data of Category: {category_name} To Shopify Store."
            )
            # Note: The add_product_in_shopify method will now need to handle a list of image dictionaries
            self.shopify_api.add_product_in_shopify(scraped_data)
            self.logger.info(
                f"Saving complete data of Category: {category_name} in csv file."
            )
            self.save_to_csv(scraped_data)

        except Exception as e:
            self.logger.error(f"Error occurred during parsing the response: {str(e)}")

    def extract_product_data(self, item):
        """
        Extracts product data from the json.
        :param item:
        :return:
        """

        categories = [cat.get("name") for cat in item.get("category_hierarchy", [])]
        category2, product_category, subcategory1, subcategory2 = (
            categories + [None] * 4
        )[:4]

        description = self.extract_description(item)
        sku = item.get("sku")
        product_name = item.get("item_title")
        product_name = product_name.replace("\r\n\r\n", "")
        product_url_key = item.get("url_key").split("-")
        if sku in product_url_key:
            product_url_key = "-".join(product_url_key[1:])
        product_url = f"{self.base_url}/home/products/pdp/{product_url_key}-{sku}"

        price = item.get("retail_price")
        weight = item.get("sales_size")
        weight_unit = item.get("sales_uom_description")

        image_urls = self.extract_image_urls(item)
        cleaned_images_data = []
        for index, url in enumerate(image_urls):
            image_bytes, mime_type, file_name, error_flag = self.clean_image_bytes(
                url, f"{sku}_{index}"
            )

            if not error_flag:
                # Store the cleaned image data, ready for direct API upload
                cleaned_images_data.append(
                    {
                        "bytes": image_bytes,
                        "mime_type": mime_type,
                        "file_name": file_name,
                        "original_url": url,
                    }
                )
            else:
                self.logger.warning(
                    f"Skipping image {url} for SKU {sku} due to processing error."
                )

        ingredients = None
        allergic_ingredients = None
        check_ingredients = item.get("ingredients")
        if check_ingredients:
            ingredients = [
                ingredient.get("ingredient") for ingredient in check_ingredients
            ]
        check_allergens = item.get("allergens")
        if check_allergens:
            allergic_ingredients = [
                allergen.get("ingredient") for allergen in check_allergens
            ]

        nutrition_details = item.get("nutrition", [])
        per_serving, per_container = self.extract_nutrition(nutrition_details)

        self.logger.info(f"Scraping Product: {product_name} and Url is: {product_url}")
        self.logger.info(
            f"Successfully Scraped Complete Data of Product: {product_name} and Sku: {sku}"
        )
        return {
            "category1": "Home",
            "category2": category2,
            "product_category": product_category,
            "subcategory1": subcategory1,
            "subcategory2": subcategory2,
            "product_url": product_url,
            "sku": sku,
            "availability": item.get("availability"),
            "product_name": product_name,
            "price": price,
            "weight": weight,
            "weight_unit": weight_unit,
            "description": description,
            "characteristics": item.get("item_characteristics"),
            "ingredients": ingredients,
            "allergic_ingredients": allergic_ingredients,
            "per_serving": per_serving,
            "per_container": per_container,
            "images_data": cleaned_images_data,
        }

    def extract_description(self, item):
        """
        Extract product description.
        :param item:
        :return:
        """
        description = None
        check_description = item.get("item_story_marketing")
        if check_description:
            description_soup = BeautifulSoup(check_description, "html.parser")
            complete_description = description_soup.select("p")
            if complete_description:
                description = "\n".join(
                    [desc.get_text() for desc in complete_description]
                )
            else:
                description = check_description
            replace_brand_names = [
                "Trader Joe's",
                "traderjoes",
                "Trader Joe’s",
                "Trader joe’s",
                "Trader José",
                "Trader",
            ]
            short_forms = ["TJ's", "TJ", "TJ’s"]

            for term in short_forms:
                description = description.replace(term, "CC’s")

            for brand in replace_brand_names:
                description = description.replace(brand, "CuratedCravings™")

        return description

    def extract_image_urls(self, item):
        """
        Extracts image URLs from the item.
        :param item:
        :return:
        """
        image_urls = []
        image = f"{self.base_url}{item.get('primary_image')}"
        image_urls.append(image)
        context_image = item.get("context_image")
        if context_image:
            image_urls.append(f"{self.base_url}{context_image}")

        other_images = item.get("other_images")
        if isinstance(other_images, list):
            image_urls.extend([f"{self.base_url}{img}" for img in other_images if img])

        return image_urls

    def extract_nutrition(self, nutrition_details):
        """
        Extract nutrition facts.
        :param nutrition_details:
        :return:
        """
        per_serving = per_container = None
        if nutrition_details:
            for nutrition in nutrition_details:
                nutrition_title = nutrition.get("panel_title")
                serving_size = nutrition.get("serving_size")
                calories_per_serving = nutrition.get("calories_per_serving")
                nutrition_facts = [
                    {
                        "nutritional_item": details.get("nutritional_item"),
                        "amount": details.get("amount"),
                        "percent_dv": details.get("percent_dv"),
                    }
                    for details in nutrition.get("details", [])
                ]
                if nutrition_title == "Per container":
                    per_container = {
                        "serving_size": serving_size,
                        "calories_per_serving": calories_per_serving,
                        "nutrition_facts": nutrition_facts,
                    }
                    continue

                per_serving = {
                    "serving_size": serving_size,
                    "calories_per_serving": calories_per_serving,
                    "nutrition_facts": nutrition_facts,
                }

        return per_serving, per_container

    def clean_image_bytes(self, image_url, sku):
        """
        Downloads the image, converts it to RGB (to fix CMYK/metadata errors),
        and returns clean JPEG bytes along with metadata needed for Shopify's API.
        :param image_url: The full URL of the image to download.
        :param sku: The product SKU for unique naming.
        :return: Tuple of (image_bytes, mime_type, filename, error_flag) or (None, None, None, True) on failure.
        """
        try:
            response = requests.get(
                image_url, headers=self.IMAGE_HEADERS, stream=True, timeout=15
            )
            response.raise_for_status()

            img = Image.open(BytesIO(response.content))

            if img.mode in ("CMYK", "RGBA", "P", "LA"):
                img = img.convert("RGB")

            output_buffer = BytesIO()
            img.save(output_buffer, format="JPEG", quality=90, optimize=True)

            image_bytes = output_buffer.getvalue()
            file_name = f"cc-product-{sku}-{int(time.time())}.jpg"
            mime_type = "image/jpeg"

            self.logger.info(
                f"Successfully cleaned image for SKU {sku}. Size: {len(image_bytes)/1024:.2f} KB"
            )
            return image_bytes, mime_type, file_name, False

        except Exception as e:
            self.logger.error(
                f"Error during image cleaning for URL {image_url}: {str(e)}"
            )
            return None, None, None, True

    def save_to_csv(self, scraped_data):
        """
        Save scraped data to csv.
        :param scraped_data:
        :return:
        """

        try:
            file_name = f"Scraped_data_{self.SCRAPE_DATE_TIME}.csv"
            file_path = os.path.join("scraped_data", file_name)
            file_exists = os.path.exists(file_path)
            with open(file_path, "a", newline="", encoding="utf-8") as file:
                writer = csv.writer(file)
                if not file_exists:
                    writer.writerow(
                        [
                            "category1",
                            "category2",
                            "product_category",
                            "subcategory1",
                            "subcategory2",
                            "product_url",
                            "sku",
                            "availability",
                            "product_name",
                            "price",
                            "weight",
                            "weight_unit",
                            "description",
                            "characteristics",
                            "ingredients",
                            "allergic_ingredients",
                            "per_serving",
                            "per_container",
                            "image_urls",
                        ]
                    )
                for data in scraped_data:
                    # Minor modification to ensure the 'images_data' key is handled correctly in CSV
                    # We will output the list of original URLs instead of the bytes for the CSV
                    csv_data = data.copy()
                    csv_data["image_urls"] = [
                        img["original_url"] for img in data["images_data"]
                    ]
                    del csv_data["images_data"]

                    writer.writerow(csv_data.values())

                self.logger.info(
                    f"Successfully saved complete Data to file {file_name}"
                )

        except Exception as e:
            self.logger.error(
                f"Failed to save data to CSV. Error: {str(e)}. Ensure the file path is correct and accessible."
            )


if __name__ == "__main__":
    scraper = TraderJoeScraper()
    scraper.run()
