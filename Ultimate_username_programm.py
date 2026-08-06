all_uid = {"Harsh191", "Molotovman","Adimanav777",}
uid = input("Please enter your username: ")
if(len(uid)<=5):
    print("Username should atleast be 6 characters long, please try again.")
elif(len(uid)>12):
    print("Username should not be longer than 12 characters, please try again.")
elif(" " in uid):
    print("Username should not contain blank spaces, please try again.")
else:
    confirm = input(f"Do you confirm that your username is {uid}:[Y/N]")
    if("Y" in confirm):
        if(uid in all_uid):
            print("This username already exists, please try again.")
        else:
            print("Username confirmed! Loading...")
            all_uid.add(uid)
    elif("N" in confirm):
        print("Run the programm again.")
    else:
        print("You are supposed to answer in Y and N idiot!!!!!")

