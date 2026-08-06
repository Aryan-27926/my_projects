num = int(input("Enter the number: "))
if(num <= 1):
    print("Number is neither prime nor composite")
else:
    for i in range(2,num):
        if((num % i) == 0):
            print("This number is composite")
            break 
    else:
        print("Number is prime")