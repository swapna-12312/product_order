import mysql.connector
from flask import Flask, jsonify
from datetime import datetime, timedelta

# Initialize Flask app
app = Flask(__name__)

# --- Database Connection Configuration ---
# IMPORTANT: Replace with your actual database credentials
DB_CONFIG = {
    'host': 'localhost',
    'user': 'swapna',
    'password': 'new_password',
    'database': 'ecommerce'
}

def get_db_connection():
    """Establishes and returns a database connection."""
    return mysql.connector.connect(**DB_CONFIG)

@app.route('/api/product_sales_percentage', methods=['GET'])
def get_product_sales_percentage():
    """
    Calculates the weekly percentage of product sales by quantity.
    
    Returns a JSON object with a list of products and their sales percentages.
    """
    conn = None
    cursor = None
    try:
        # Get a database connection
        conn = get_db_connection()
        cursor = conn.cursor(dictionary=True)

        # Calculate the date for one week ago
        one_week_ago = (datetime.now() - timedelta(days=7)).strftime('%Y-%m-%d')

        # SQL query to get the total quantity sold for each product in the last 7 days
        # We join orders and order_items tables and filter by order_date
        sql_query_sales = """
            SELECT 
                oi.product_id, 
                SUM(oi.quantity) AS total_quantity_sold
            FROM 
                order_items oi
            JOIN 
                orders o ON oi.order_id = o.order_id
            WHERE 
                o.order_date >= %s
            GROUP BY 
                oi.product_id;
        """
        cursor.execute(sql_query_sales, (one_week_ago,))
        sales_data = cursor.fetchall()
        
        # Calculate the total quantity of ALL products sold in the last 7 days
        total_quantity_all_products = sum(item['total_quantity_sold'] for item in sales_data)

        # If no sales data is found, return an empty list
        if total_quantity_all_products == 0:
            return jsonify({"product_sales_percentage": []})

        # Get product names for each product ID from the sales data
        product_ids = [item['product_id'] for item in sales_data]
        sql_query_products = f"SELECT product_id, name FROM products WHERE product_id IN ({', '.join(['%s'] * len(product_ids))});"
        cursor.execute(sql_query_products, tuple(product_ids))
        products_data = {row['product_id']: row['name'] for row in cursor.fetchall()}

        # Calculate the percentage for each product
        results = []
        for item in sales_data:
            product_id = item['product_id']
            quantity = item['total_quantity_sold']
            percentage = (quantity / total_quantity_all_products) * 100
            
            results.append({
                "product_id": product_id,
                "product_name": products_data.get(product_id, "Unknown Product"),
                "total_quantity_sold": quantity,
                "percentage_of_total_sales": round(percentage, 2)
            })

        return jsonify({"product_sales_percentage": results})

    except mysql.connector.Error as err:
        return jsonify({"error": f"Database error: {err}"}), 500
    finally:
        if cursor:
            cursor.close()
        if conn:
            conn.close()

if __name__ == '__main__':
    # Run the app on host 0.0.0.0 to make it accessible externally
    app.run(host='localhost', debug=True)