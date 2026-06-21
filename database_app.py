import mysql.connector as c

con=c.connect(host='localhost',user='root',password='root')
if con.is_connected():
    print("Connection Successful")
else:
    print("Not Connected")

db="MULTISTORE_MANAGEMENT_SYSTEM"
cur=con.cursor()
cur.execute("create database if not exists %s"%(db,))
con.commit()
temp="use "+db
cur.execute(temp)

temp="create table if not exists Product_Details (P_code int primary key, P_name varchar(25), P_price float, Total_stock int, Category varchar(50), P_brand varchar(45))"
cur.execute(temp)
con.commit()

def insertion():
    P_code=int(input("Enter the product code: "))
    P_name=input("Enter the product name : ")
    P_price=float(input("Enter the product price : "))
    Total_stock=int(input("Enter the total stock: "))
    Category=input("Enter the category of the product : ")
    P_brand=input("Enter the brand of the product : ")
    
    # THIS IS THE FIX - Use %s placeholders and pass values as tuple
    record="INSERT INTO Product_Details(P_code, P_name, P_price, Total_stock, Category, P_brand) VALUES (%s, %s, %s, %s, %s, %s)"
    my=con.cursor()
    my.execute(record, (P_code, P_name, P_price, Total_stock, Category, P_brand))
    con.commit()
    print()
    print("                           ---------------------------Record Insert Successfully-----------------------------")
    print()





    temp="create table if not exists Product_Details (P_code int primary key, P_name varchar(25), P_price DECIMAL(10, 2), Total_stock int, Category varchar(50), P_brand varchar(45))"
cur.execute(temp)
con.commit()