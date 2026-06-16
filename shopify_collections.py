import shopify
from logger import setup_logging


class Collections:

    logger = setup_logging()

    def __init__(self):
        self.shopify = shopify

    def create_collection(
        self,
        parent_title,
        subcategory1_title,
        subcategory2_title,
        tag_titles,
        whats_new_title,
    ):
        """
        Creates a parent collection and a subcategory collection in Shopify if they do not already exist.
        Checks for existing collections based on titles. If the collections exist, it reuses them; otherwise,
        it creates new ones.
        :param parent_collection_title:
        :param subcategory_collection_title:
        :return:
        """

        self.logger.info(
            "Creating collections based on category names if not already created!"
        )
        parent_collection = None
        subcategory1_collection = None
        subcategory2_collection = None

        existing_new_collection = self.shopify.CustomCollection.find(
            title=whats_new_title
        )
        if existing_new_collection:
            whats_new_collection = existing_new_collection[0]
            self.logger.info(f"Collection '{whats_new_title}' already exists.")

        else:
            whats_new_collection = self.shopify.CustomCollection()
            whats_new_collection.title = whats_new_title

            if whats_new_collection.save():
                self.logger.info(
                    f"Collection '{whats_new_title}' created successfully."
                )
            else:
                self.logger.error(f"Error creating collection '{whats_new_title}'.")

        if parent_title:
            existing_parent_collections = self.shopify.CustomCollection.find(
                title=parent_title
            )
            if existing_parent_collections:
                parent_collection = existing_parent_collections[0]
                self.logger.info(f"Collection '{parent_title}' already exists.")
            else:
                parent_collection = self.shopify.CustomCollection()
                parent_collection.title = parent_title

                if parent_collection.save():
                    self.logger.info(
                        f"Collection '{parent_title}' created successfully."
                    )
                else:
                    self.logger.error(f"Error creating collection '{parent_title}'.")

        if subcategory1_title:
            existing_subcategory1_collection = self.shopify.CustomCollection.find(
                title=subcategory1_title
            )
            if existing_subcategory1_collection:
                subcategory1_collection = existing_subcategory1_collection[0]
                self.logger.info(
                    f"SubCollection '{subcategory1_title}' already exists."
                )
            else:
                subcategory1_collection = self.shopify.CustomCollection()
                subcategory1_collection.title = subcategory1_title
                if subcategory1_collection.save():
                    self.logger.info(
                        f"SubCollection '{subcategory1_title}' created successfully."
                    )
                else:
                    self.logger.error(
                        f"Error creating SubCollection '{subcategory1_title}'."
                    )

        if subcategory2_title:
            existing_subcategory2_collection = self.shopify.CustomCollection.find(
                title=subcategory2_title
            )
            if existing_subcategory2_collection:
                subcategory2_collection = existing_subcategory2_collection[0]
                self.logger.info(
                    f"SubCollection '{subcategory2_title}' already exists."
                )
            else:
                subcategory2_collection = self.shopify.CustomCollection()
                subcategory2_collection.title = subcategory2_title
                if subcategory2_collection.save():
                    self.logger.info(
                        f"SubCollection '{subcategory2_title}' created successfully."
                    )
                else:
                    self.logger.error(
                        f"Error creating SubCollection '{subcategory2_title}'."
                    )

        tag_collections = []
        if tag_titles:
            for tag_title in tag_titles:
                existing_tag_collections = self.shopify.CustomCollection.find(
                    title=tag_title
                )
                if existing_tag_collections:
                    tag_collection = existing_tag_collections[0]
                    self.logger.info(f"Collection '{tag_title}' already exists.")
                else:
                    tag_collection = self.shopify.CustomCollection()
                    tag_collection.title = tag_title

                    if tag_collection.save():
                        self.logger.info(
                            f"Collection '{tag_title}' created successfully."
                        )
                    else:
                        self.logger.error(f"Error creating collection '{tag_title}'.")

                tag_collections.append(tag_collection)

        return (
            parent_collection,
            subcategory1_collection,
            subcategory2_collection,
            tag_collections,
            whats_new_collection,
        )

    def assign_product_to_collection(self, product_id, **kwargs):
        """
        Assigns a product to both a parent collection and a subcategory collection in Shopify.
        The function first ensures that the collections exist (or creates them if they don't).
        Then, it adds the product to both collections.
        :param product_id:
        :param productCategory:
        :param subcategory1:
        :return:
        """

        self.logger.info("Assigning product to a specific collection.")
        parent_collection_title = kwargs["product_category"]
        subcategory1_collection_title = kwargs["subcategory1"]
        subcategory2_collection_title = kwargs["subcategory2"]
        tag_collection_titles = kwargs["characteristics"]
        new_collection_title = "What's New"

        (
            parent_collection,
            subcategory1_collection,
            subcategory2_collection,
            tag_collections,
            new_collection,
        ) = self.create_collection(
            parent_collection_title,
            subcategory1_collection_title,
            subcategory2_collection_title,
            tag_collection_titles,
            new_collection_title,
        )

        if new_collection:
            collect_whatsnew = self.shopify.Collect()
            collect_whatsnew.product_id = product_id
            collect_whatsnew.collection_id = new_collection.id
            if collect_whatsnew.save():
                self.logger.info(
                    f"Product '{product_id}' added to collection '{new_collection_title}'."
                )
            else:
                self.logger.error(
                    f"Error adding product '{product_id}' to collection '{new_collection_title}'."
                )

        if parent_collection:
            collect_parent = self.shopify.Collect()
            collect_parent.product_id = product_id
            collect_parent.collection_id = parent_collection.id
            if collect_parent.save():
                self.logger.info(
                    f"Product '{product_id}' added to collection '{parent_collection_title}'."
                )
            else:
                self.logger.error(
                    f"Error adding product '{product_id}' to collection '{parent_collection_title}'."
                )

        if subcategory1_collection:
            collect_subcategory1 = self.shopify.Collect()
            collect_subcategory1.product_id = product_id
            collect_subcategory1.collection_id = subcategory1_collection.id
            if collect_subcategory1.save():
                self.logger.info(
                    f"Product '{product_id}' added to SubCollection1 '{subcategory1_collection_title}'."
                )
            else:
                self.logger.error(
                    f"Error adding product '{product_id}' SubCollection1 '{subcategory1_collection_title}'."
                )

        if subcategory2_collection:
            collect_subcategory2 = self.shopify.Collect()
            collect_subcategory2.product_id = product_id
            collect_subcategory2.collection_id = subcategory2_collection.id
            if collect_subcategory2.save():
                self.logger.info(
                    f"Product '{product_id}' added to SubCollection2 '{subcategory2_collection_title}'."
                )
            else:
                self.logger.error(
                    f"Error adding product '{product_id}' SubCollection2 '{subcategory2_collection_title}'."
                )

        if tag_collections:
            for tag_collection in tag_collections:
                collect_tag = self.shopify.Collect()
                collect_tag.product_id = product_id
                collect_tag.collection_id = tag_collection.id
                if collect_tag.save():
                    self.logger.info(
                        f"Product '{product_id}' added to collection '{tag_collection.title}'."
                    )
                else:
                    self.logger.error(
                        f"Error adding product '{product_id}' to collection '{tag_collection.title}'."
                    )
