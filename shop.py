import json
import os
from collections import deque
from datetime import datetime

DATA_FILE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "shop_data.json")
CATEGORIES = ("Electronics", "Grocery", "Stationery", "Clothing")
LOW_STOCK = 5
DISCOUNTS = ((10000, 0.10), (5000, 0.05))

SAMPLE = [
    (101, "Wireless Mouse", "Electronics", 1200, 15),
    (102, "Keyboard", "Electronics", 2500, 8),
    (103, "USB Drive 32GB", "Electronics", 900, 4),
    (201, "Rice 5kg", "Grocery", 1800, 20),
    (202, "Cooking Oil 1L", "Grocery", 550, 30),
    (301, "Notebook", "Stationery", 150, 100),
    (302, "Gel Pen Pack", "Stationery", 250, 3),
    (401, "T-Shirt", "Clothing", 1000, 12),
]

products = {}
cart = {}
history = []
undo_stack = []


def load_data():
    if os.path.exists(DATA_FILE):
        try:
            with open(DATA_FILE) as f:
                data = json.load(f)
            products.update({int(k): v for k, v in data["products"].items()})
            history.extend(data["history"])
            return
        except (OSError, ValueError, KeyError):
            print("Saved file is damaged. Loading sample data.")
            os.replace(DATA_FILE, DATA_FILE + ".bak")
    for pid, name, cat, price, qty in SAMPLE:
        products[pid] = {"name": name, "category": cat, "price": price, "stock": qty}


def save_data():
    with open(DATA_FILE, "w") as f:
        json.dump({"products": products, "history": history}, f, indent=2)


def read_int(prompt, minimum=0):
    while True:
        try:
            value = int(input(prompt))
            if value >= minimum:
                return value
        except ValueError:
            pass
        print(f"Enter a whole number of at least {minimum}.")


def read_id():
    pid = read_int("Product ID: ", 1)
    if pid not in products:
        print("Product not found.")
        return None
    return pid


def read_category():
    for i, cat in enumerate(CATEGORIES, 1):
        print(f"{i}. {cat}")
    while True:
        choice = read_int("Category number: ", 1)
        if choice <= len(CATEGORIES):
            return CATEGORIES[choice - 1]
        print("Invalid category.")


def show(ids):
    if not ids:
        print("No products found.")
        return
    print(f"\n{'ID':<6}{'Name':<22}{'Category':<14}{'Price':>8}{'Stock':>7}")
    print("-" * 57)
    for pid in ids:
        p = products[pid]
        flag = "  LOW" if p["stock"] <= LOW_STOCK else ""
        print(f"{pid:<6}{p['name']:<22}{p['category']:<14}{p['price']:>8}{p['stock']:>7}{flag}")


def view_products():
    show(sorted(products))


def add_product():
    pid = read_int("New product ID: ", 1)
    if pid in products:
        print("ID already exists.")
        return
    name = input("Name: ").strip()
    if not name:
        print("Name cannot be empty.")
        return
    products[pid] = {
        "name": name,
        "category": read_category(),
        "price": read_int("Price (Rs): ", 1),
        "stock": read_int("Stock: "),
    }
    save_data()
    print("Product added.")


def update_product():
    pid = read_id()
    if pid is None:
        return
    products[pid]["price"] = read_int("New price (Rs): ", 1)
    products[pid]["stock"] = read_int("New stock: ")
    if pid in cart:
        cart[pid] = min(cart[pid], products[pid]["stock"])
        if cart[pid] == 0:
            del cart[pid]
    undo_stack.clear()
    save_data()
    print("Product updated.")


def remove_product():
    pid = read_id()
    if pid is None:
        return
    del products[pid]
    cart.pop(pid, None)
    undo_stack.clear()
    save_data()
    print("Product removed.")


def search_products():
    key = input("Enter name or ID: ").strip().lower()
    if not key:
        print("Search cannot be empty.")
        return
    show([pid for pid, p in products.items() if key == str(pid) or key in p["name"].lower()])


def filter_category():
    cat = read_category()
    show([pid for pid, p in products.items() if p["category"] == cat])


def sort_products():
    print("1. Name  2. Price  3. Stock")
    key = {1: "name", 2: "price", 3: "stock"}.get(read_int("Sort by: ", 1))
    if key is None:
        print("Invalid choice.")
        return
    show(sorted(products, key=lambda pid: products[pid][key]))


def set_quantity(pid, qty):
    undo_stack.append((pid, cart.get(pid, 0)))
    if qty == 0:
        cart.pop(pid, None)
    else:
        cart[pid] = qty


def add_to_cart():
    view_products()
    pid = read_id()
    if pid is None:
        return
    qty = read_int("Quantity: ", 1)
    total = cart.get(pid, 0) + qty
    if total > products[pid]["stock"]:
        print(f"Only {products[pid]['stock']} in stock.")
        return
    set_quantity(pid, total)
    print("Added to cart.")


def change_cart():
    view_cart()
    if not cart:
        return
    pid = read_int("Product ID: ", 1)
    if pid not in cart:
        print("Item is not in cart.")
        return
    qty = read_int("New quantity (0 to remove): ")
    if qty > products[pid]["stock"]:
        print(f"Only {products[pid]['stock']} in stock.")
        return
    set_quantity(pid, qty)
    print("Cart updated.")


def undo():
    if not undo_stack:
        print("Nothing to undo.")
        return
    pid, qty = undo_stack.pop()
    if qty == 0:
        cart.pop(pid, None)
    else:
        cart[pid] = qty
    print("Last cart action undone.")


def calculate_bill():
    subtotal = sum(products[pid]["price"] * qty for pid, qty in cart.items())
    rate = next((r for limit, r in DISCOUNTS if subtotal >= limit), 0)
    discount = round(subtotal * rate, 2)
    return subtotal, discount, subtotal - discount


def view_cart():
    if not cart:
        print("Cart is empty.")
        return
    print(f"\n{'ID':<6}{'Name':<22}{'Qty':>5}{'Price':>9}{'Total':>10}")
    print("-" * 52)
    for pid, qty in cart.items():
        p = products[pid]
        print(f"{pid:<6}{p['name']:<22}{qty:>5}{p['price']:>9}{p['price'] * qty:>10}")
    subtotal, discount, final = calculate_bill()
    print("-" * 52)
    print(f"Subtotal: Rs {subtotal}")
    print(f"Discount: Rs {discount:.2f}")
    print(f"Final Bill: Rs {final:.2f}")


def checkout():
    view_cart()
    if not cart or input("Confirm purchase? (y/n): ").strip().lower() != "y":
        return
    items = []
    for pid, qty in cart.items():
        products[pid]["stock"] -= qty
        items.append([pid, products[pid]["name"], qty])
        if products[pid]["stock"] <= LOW_STOCK:
            print(f"Low stock alert: {products[pid]['name']} ({products[pid]['stock']} left)")
    history.append({
        "date": datetime.now().strftime("%Y-%m-%d %H:%M"),
        "items": items,
        "total": calculate_bill()[2],
    })
    cart.clear()
    undo_stack.clear()
    save_data()
    print("Purchase successful. Thank you!")


def low_stock():
    print("\nLow stock products:")
    show([pid for pid, p in products.items() if p["stock"] <= LOW_STOCK])


def view_history():
    if not history:
        print("No purchases yet.")
    for number, order in enumerate(history, 1):
        print(f"\nOrder {number} | {order['date']} | Rs {order['total']:.2f}")
        for pid, name, qty in order["items"]:
            print(f"   {name} x {qty}")


def recommend():
    bought = [item[0] for order in history for item in order["items"]]
    seen = set(cart) | set(bought)
    liked = {products[pid]["category"] for pid in seen if pid in products}
    picks = deque(
        pid for pid, p in products.items()
        if p["stock"] > 0 and pid not in cart and (not liked or p["category"] in liked)
    )
    print("\nRecommended for you:")
    show([picks.popleft() for _ in range(min(3, len(picks)))])


MENU = (
    ("View products", view_products),
    ("Add product", add_product),
    ("Update product", update_product),
    ("Remove product", remove_product),
    ("Search product", search_products),
    ("Filter by category", filter_category),
    ("Sort products", sort_products),
    ("Add to cart", add_to_cart),
    ("Change / remove cart item", change_cart),
    ("Undo last cart action", undo),
    ("View cart and bill", view_cart),
    ("Checkout", checkout),
    ("Low stock report", low_stock),
    ("Purchase history", view_history),
    ("Recommendations", recommend),
)


def main():
    load_data()
    while True:
        print("\n===== SHOPPING CART AND INVENTORY SYSTEM =====")
        for number, (label, _) in enumerate(MENU, 1):
            print(f"{number:>2}. {label}")
        print(" 0. Exit")
        choice = read_int("Choice: ")
        if choice == 0:
            save_data()
            print("Goodbye!")
            break
        if choice <= len(MENU):
            MENU[choice - 1][1]()
        else:
            print("Invalid choice.")


if __name__ == "__main__":
    try:
        main()
    except (KeyboardInterrupt, EOFError):
        print("\nProgram closed.")
