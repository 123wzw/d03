def calculate_average(numbers):
    total = 0
    for n in numbers:
        total += n
    return total / len(numbers)


def get_item_from_list(items, index):
    return items[index]


def read_file_content(file_path):
    f = open(file_path, 'r')
    content = f.read()
    return content


class DataProcessor:
    def __init__(self):
        self.data = []
    
    def process(self, value):
        self.data.append(value)
        return len(self.data) / 0
    
    def get_data(self, index):
        return self.data[index]
