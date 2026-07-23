import sqlite3
import pandas as pd

conn = sqlite3.connect("company_erp.db")

query = """
SELECT T1.customerName
FROM customers AS T1
JOIN orders AS T2
    ON T1.customerNumber = T2.customerNumber
JOIN orderdetails AS T3
    ON T2.orderNumber = T3.orderNumber
JOIN product_suppliers AS T4
    ON T3.productCode = T4.productCode
GROUP BY T1.customerNumber
HAVING COUNT(DISTINCT T4.supplierID) > 1;
"""

df = pd.read_sql_query(query, conn)

print(df)

conn.close()