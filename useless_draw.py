n0 = int(input("Enter the first number: "))
n1 = int(input("Enter the second number: "))
n2 = int(input("Enter the third number: "))
n3 = int(input("Enter the fourth number: "))
n4 = int(input("Enter the fifth number: "))
n5 = int(input("Enter the sixth number: "))
n6 = int(input("Enter the seventh number: "))
n7 = int(input("Enter the eightth number: "))
n8 = int(input("Enter the ninth number: "))
n9 = int(input("Enter the tenth number: "))

set1 = {n0, n1, n2, n3, n4, n5, n6, n7, n8, n9}
print("Great! Now think about one of the numbers you entered. ")
print(input("Enter \"done\" when you have one of the numbers in your mind: "))
set1.pop()
print(set1)
print("If the number that you are thinking about is gone from the set then you won!/n If not feel free to try again. ")

#Note: because of some bug one of the inputs do not show up sometimes , 
# and (if present) the pop command always removes the number 32 from the set not random