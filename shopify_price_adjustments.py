import csv


class PriceAdjustments:
    def __init__(self):
        self.file_path = "price_adjustments.csv"

    def read_price_adjustments(self):
        """
        Read price adjustments from csv.
        :return:
        """
        data_as_dicts = []

        with open(self.file_path, newline="", encoding="utf-8") as csvfile:
            csvreader = csv.DictReader(csvfile)

            for row in csvreader:
                data_as_dicts.append(row)

        return data_as_dicts[0]

    def price_adjustments(self, price):
        """
        Adjusts the product price based on delivery, payment processing, operating fees,
        and profit margin.
        :param price:
        :return:
        """
        delivery_fee = 0.0
        payment_proccess_fee = 0.0
        operating_fee = 0.0
        profit = 0.0

        all_adjustments = self.read_price_adjustments()

        profit_percentage = all_adjustments["profit_percentage"]
        delivery_percentage = all_adjustments["delivery_percentage"]
        payment_proccess_per = all_adjustments["payment_proccessing_percentage"]
        operating_percentage = all_adjustments["operating_percentage"]

        fixed_profit = all_adjustments["fixed_profit"]
        fixed_delivery = all_adjustments["fixed_delivery"]
        fixed_payment_proccess = all_adjustments["fixed_payment_proccess"]
        fixed_operating = all_adjustments["fixed_operating"]

        if delivery_percentage:
            delivery_fee = (float(delivery_percentage) / 100) * price
            delivery_fee = round(delivery_fee, 2)

        if fixed_delivery:
            delivery_fee = float(fixed_delivery)

        if payment_proccess_per:
            payment_proccess_fee = (float(payment_proccess_per) / 100) * price
            payment_proccess_fee = round(payment_proccess_fee, 2)

        if fixed_payment_proccess:
            payment_proccess_fee = float(fixed_payment_proccess)

        if operating_percentage:
            operating_fee = (float(operating_percentage) / 100) * price
            operating_fee = round(operating_fee, 2)

        if fixed_operating:
            operating_fee = float(fixed_operating)

        if profit_percentage:
            profit = float(profit_percentage) / 100

        if fixed_profit:
            profit = float(fixed_profit)

        adjusted_cost = price + delivery_fee + payment_proccess_fee + operating_fee

        final_price = adjusted_cost * (1 + profit)

        rounded_final_price = round(final_price, 2)
        return rounded_final_price
