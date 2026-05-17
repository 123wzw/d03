def calculate_average(numbers):
    total = 0
    for n in numbers:
        total += n
    return total / len(numbers)

def search_item(items, target):
    for i in range(len(items)):
        if items[i] == target:
            return items[i]
    return None

def process_data(data):
    result = []
    for i in range(len(data)):
        if data[i] is not None:
            result.append(data[i] * 2)
    return result

class UserManager:
    def __init__(self):
        self.users = {}
    
    def add_user(self, name, age):
        self.users[name] = age
    
    def get_user_age(self, name):
        return self.users[name]
