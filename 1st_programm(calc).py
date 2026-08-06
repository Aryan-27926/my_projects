# just a calculater

print("This calculator will add, subtract, multiply and divide any two numbers of your choice")

a = int(input("Enter the first number:"))
b = int(input("Enter the second number:"))

print ("the value of ", a,"+", b, " is: ", a+b)
print ("the value of ", a,"-", b, " is: ", a-b)
print ("the value of ", a,"*", b, " is: ", a*b)
if b == 0:
    print("Can't divide a number by 0")
else:
    print ("the value of ", a,"/", b, " is: ", a/b)

