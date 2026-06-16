import datetime
import os
import json
import shopify
import base64
from dotenv import load_dotenv
from logger import setup_logging
from shopify_collections import Collections
from shopify_price_adjustments import PriceAdjustments

load_dotenv()


class Shopify:
    logger = setup_logging()
    CURRENT_TIME = datetime.datetime.now(datetime.timezone.utc)

    def __init__(self):
        """
        Initialize shopify, Shopify Access Token.
        Then setup the shopify session.
        """
        self.access_token = os.getenv("SHOPIFY_ACCESS_TOKEN")
        self.domain_name = os.getenv("SHOPIFY_DOMAIN_NAME")
        self.shopify = shopify
        self.setup_session()
        self.assign_collection = Collections()
        self.price_adjuster = PriceAdjustments()
        self.remove_older_products()

    def setup_session(self):
        """
        Sets up the Shopify session using the provided domain name and access token.
        :return:
        """
        shop_url = "https://{domain_name}.myshopify.com/admin/api/2023-01/products.json".format(
            domain_name=self.domain_name
        )
        session = self.shopify.Session(shop_url, "2023-01", self.access_token)
        shopify.ShopifyResource.activate_session(session)
        self.logger.info("Session setup Successfully")

    def add_product_in_shopify(self, products):
        """
        Add Products in Shopify store.
        Iterate through each product and insert it to the store.
        """
        count = 0
        all_existing_products = self.get_existing_products()
        for product in products:
            try:
                shopify_product = self.shopify.Product()
                self.logger.info(
                    "Checking for product if exists already than compare the price and keep the higher price."
                )
                product_exists = self.update_existing_product_price(
                    product, all_existing_products
                )
                if product_exists:
                    continue
                count += 1
                self.add_new_product(shopify_product, product)
                self.logger.info(
                    f"Successfully inserted Product: {product["product_name"]} Sku: {product["sku"]}"
                )

            except Exception as e:
                self.logger.error(
                    "Error while inserting the {title} Product: {error}".format(
                        title=product["product_name"], error=str(e)
                    )
                )

        self.logger.info("Total Products Inserted: {count}".format(count=count))

    def remove_older_products(self):
        """
        Check if products are older than 14 days then remove these products from What's New Collection.
        :return:
        """
        self.logger.info(
            "Checking for products which are older than 14 days. So we can remove them from what's new collection."
        )
        whats_new_title = "What's New"
        collection_exists = self.shopify.CustomCollection.find(title=whats_new_title)
        if collection_exists:
            whats_new_collection = collection_exists[0]
            whats_new_collection_id = whats_new_collection.id
            collects = self.shopify.Collect.find(collection_id=whats_new_collection_id)

            for collect in collects:
                created_at = datetime.datetime.strptime(
                    collect.created_at, "%Y-%m-%dT%H:%M:%S%z"
                )
                threshold_time = self.CURRENT_TIME - datetime.timedelta(days=14)

                if created_at < threshold_time:
                    old_product = self.shopify.Product.find(collect.product_id)
                    self.logger.info(
                        f"Product {old_product.title} is older than 14 days. Removing from What's New collection."
                    )
                    self.shopify.Collect.delete(collect.id)

    def get_existing_products(self):
        """
        Get all existing records from shopify store.
        :return:
        """
        products = []
        next_page_info = None

        while True:
            if next_page_info:
                products_batch = self.shopify.Product.find(
                    limit=250, page_info=next_page_info
                )
            else:
                products_batch = self.shopify.Product.find(limit=250)

            products.extend(products_batch)

            if (
                hasattr(products_batch, "next_page_url")
                and products_batch.next_page_url
            ):
                next_page_url = products_batch.next_page_url
                next_page_info = next_page_url.split("page_info=")[1]
            else:
                break

        return products

    def update_existing_product_price(self, product, existing_products):
        """
        Verifies if the product exists and updates its price if it differs from the new price.
        :param product:
        :param existing_products:
        :return:
        """
        try:
            product_exists = False
            for item in existing_products:
                item_variants = item.variants
                for variant in item_variants:
                    if variant.sku == product["sku"]:
                        existing_price = variant.price
                        existing_price = float(existing_price)
                        new_price = self.price_adjuster.price_adjustments(
                            float(product["price"])
                        )
                        if existing_price != new_price:

                            variant.price = new_price
                            if variant.save():
                                self.logger.info(
                                    f"Price Updated of existing product:"
                                    f" {product['product_name']} with sku: {product['sku']}"
                                )
                            else:
                                self.logger.error(
                                    f"Error while updating the price of "
                                    f"product: {product['product_name']} with sku: {product['sku']}"
                                )
                        else:
                            self.logger.info(
                                f"Price is equals to existing product price so skipping update process of"
                                f" {product['product_name']} with sku: {product['sku']}"
                            )
                        product_exists = True
                        break
                if product_exists:
                    break

            return product_exists

        except Exception as e:
            self.logger.error(f"Error updating price of the existing product: {str(e)}")

    def add_new_product(self, shopify_product, product):
        """
        Add a new product to store
        :param shopify_product:
        :param product:
        :return:
        """
        self.logger.info(
            "Mapping the products with shopify product fields accurately for REST API upload."
        )
        shopify_product.title = product["product_name"]
        shopify_product.body_html = product["description"]
        shopify_product.vendor = "CuratedCravings™"
        shopify_product.tags = product["characteristics"]
        url_key = product["product_url"]
        if url_key:
            url_key = url_key.split("pdp/")[1]
            shopify_product.handle = url_key

        images_for_rest = []
        # NOTE: product["images_data"] should contain image bytes, not just URLs.
        # Assuming product["images_data"] is the correct key holding the list of dicts with 'bytes' and 'file_name'
        for image_data in product.get("images_data", []):
            try:
                base64_encoded_image = base64.b64encode(image_data["bytes"]).decode(
                    "utf-8"
                )
                images_for_rest.append(
                    {
                        "attachment": base64_encoded_image,
                        "filename": image_data.get("file_name", "product_image.jpg"),
                        "alt": product["product_name"],
                    }
                )
                self.logger.info(
                    f"Prepared image {image_data.get('file_name', 'product_image.jpg')} for REST API upload."
                )

            except Exception as e:
                self.logger.error(f"Error encoding image for REST API: {str(e)}")

        shopify_product.images = images_for_rest

        # Variants (Since it's a single product without variants, we will create one default variant)
        supported_weight_units = ["oz", "lb", "kg", "g"]
        variant = shopify.Variant()
        variant.sku = product["sku"]  # SKU
        calculated_price = self.price_adjuster.price_adjustments(
            float(product["price"])
        )
        variant.price = calculated_price  # Price
        variant.weight = product["weight"]  # Weight
        weight_unit = str(product["weight_unit"]).lower()
        if weight_unit in supported_weight_units:
            variant.weight_unit = weight_unit
        else:
            variant.weight_unit = None

        variant.inventory_management = "shopify"
        variant.inventory_policy = "deny"

        shopify_product.variants = [variant]

        if shopify_product.save():
            self.logger.info(
                "Product successfully added! Product Name: {product_name}, SKU: {sku}".format(
                    product_name=product["product_name"], sku=product["sku"]
                )
            )

            self.update_inventory_level(shopify_product, product["availability"])
        else:
            self.logger.error("Error: ", shopify_product.errors.full_messages())

        self.create_meta_fields(product, shopify_product, supported_weight_units)
        self.assign_collection.assign_product_to_collection(
            shopify_product.id,
            product_category=product["product_category"],
            subcategory1=product["subcategory1"],
            subcategory2=product["subcategory2"],
            characteristics=product["characteristics"],
        )

    def create_meta_fields(self, product, shopify_product, supported_weight_units):
        """
        Creates and assigns metafields (e.g., weight unit, ingredients, nutritional facts) to the product in Shopify.
        :param product:
        :param shopify_product:
        :param supported_weight_units:
        :return:
        """

        self.logger.info("Creating meta fields to add more details of product.")
        metafields = []

        if str(product["weight_unit"]).lower() not in supported_weight_units:
            metafields.append(
                {
                    "namespace": "weight",
                    "key": "unit",
                    "value": product["weight_unit"],
                    "value_type": "string",
                }
            )

        if product["ingredients"]:
            metafields.append(
                {
                    "namespace": "nutritional_info",
                    "key": "ingredients",
                    "value": "\n".join(product["ingredients"]),
                    "value_type": "string",
                }
            )

        if product["allergic_ingredients"]:
            metafields.append(
                {
                    "namespace": "nutritional_info",
                    "key": "allergic_ingredients",
                    "value": "\n".join(product["allergic_ingredients"]),
                    "value_type": "string",
                }
            )

        if product["per_serving"]:
            per_serving = json.dumps(product["per_serving"])
            metafields.append(
                {
                    "namespace": "nutritional_info",
                    "key": "nutrition_facts_per_serving",
                    "value": per_serving,
                    "value_type": "string",
                }
            )

        if product["per_container"]:
            per_container = json.dumps(product["per_container"])
            metafields.append(
                {
                    "namespace": "nutritional_info",
                    "key": "nutrition_facts_per_container",
                    "value": per_container,
                    "value_type": "string",
                }
            )

        for metafield in metafields:
            metafield_data = self.shopify.Metafield()
            metafield_data.namespace = metafield["namespace"]
            metafield_data.key = metafield["key"]
            metafield_data.value = metafield["value"]
            metafield_data.value_type = metafield["value_type"]
            metafield_data.owner_resource = "product"
            metafield_data.owner_id = shopify_product.id

            metafield_data.save()

    def update_inventory_level(self, shopify_product, availability):
        """
        Updates the inventory level for a product variant based on its availability status.
        :param shopify_product:
        :param availability:
        :return:
        """

        self.logger.info("Updating Inventory Level of the product.")
        for variant in shopify_product.variants:
            inventory_quantity = 100 if availability == "1" else 0

            try:
                inventory_item_id = variant.inventory_item_id
                locations = shopify.Location.find()

                if locations:
                    location_id = locations[0].id
                    shopify.InventoryLevel.set(
                        inventory_item_id=inventory_item_id,
                        location_id=location_id,
                        available=inventory_quantity,
                    )
                    self.logger.info(
                        f"Inventory updated to {inventory_quantity} at location {location_id}"
                        f" for variant SKU {variant.sku}"
                    )
                else:
                    self.logger.error(
                        "Error: No locations found in your Shopify store."
                    )
            except Exception as e:
                self.logger.error(f"Error updating inventory: {str(e)}")
