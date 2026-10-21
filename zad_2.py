from datetime import date
from zad_1 import Student

class Library:
    def __init__(self, city: str, street: str, zip_code: str, open_hours: str, phone: str):
        self.city = city
        self.street = street
        self.zip_code = zip_code
        self.open_hours = open_hours
        self.phone = phone

    def __str__(self) -> str:
        return (f"Biblioteka: {self.street}, {self.zip_code} {self.city}, "
                f"godziny otwarcia: {self.open_hours}, tel. {self.phone}")

class Employee:
    def __init__(self, first_name: str, last_name: str, hire_date: date, birth_date: date,
                 city: str, street: str, zip_code: str, phone: str):
        self.first_name = first_name
        self.last_name = last_name
        self.hire_date = hire_date
        self.birth_date = birth_date
        self.city = city
        self.street = street
        self.zip_code = zip_code
        self.phone = phone

    def __str__(self) -> str:
        return (f"Pracownik: {self.first_name} {self.last_name}, "
                f"ur. {self.birth_date}, zatrudniony {self.hire_date}, "
                f"adres: {self.street}, {self.zip_code} {self.city}, tel. {self.phone}")


class Book:
    def __init__(self, library: Library, publication_date: date, author_name: str,
                 author_surname: str, number_of_pages: int):
        self.library = library
        self.publication_date = publication_date
        self.author_name = author_name
        self.author_surname = author_surname
        self.number_of_pages = number_of_pages

    def __str__(self) -> str:
        return (f"Książka: {self.author_name} {self.author_surname}, "
                f"wydana {self.publication_date}, stron: {self.number_of_pages}\n"
                f"    {self.library}")


class Order:
    def __init__(self, employee: Employee, student: Student, books: list[Book], order_date: date):
        self.employee = employee
        self.student = student
        self.books = books
        self.order_date = order_date

    def __str__(self) -> str:
        ksiazki = "\n".join(f"  - {b}" for b in self.books)
        return (f"Zamówienie z dnia {self.order_date}\n"
                f"  {self.employee}\n"
                f"  {self.student}\n"
                f"  Książki:\n{ksiazki}")


if __name__ == "__main__":
    lib1 = Library("Warszawa", "Marszałkowska 1", "00-001", "8:00-16:00", "111-222-333")
    lib2 = Library("Katowice", "Rynek 5", "40-001", "9:00-17:00", "444-555-666")

    books = [
        Book(lib1, date(2001, 5, 1), "Adam", "Mickiewicz", 300),
        Book(lib1, date(1999, 3, 12), "Henryk", "Sienkiewicz", 450),
        Book(lib2, date(2010, 8, 20), "Olga", "Tokarczuk", 520),
        Book(lib2, date(2015, 1, 9), "Stanisław", "Lem", 280),
        Book(lib1, date(1985, 11, 30), "Bolesław", "Prus", 600),
    ]

    employees = [
        Employee("Piotr", "Zieliński", date(2015, 4, 1), date(1985, 2, 14),
                 "Warszawa", "Długa 3", "00-002", "500-100-100"),
        Employee("Maria", "Lis", date(2018, 9, 15), date(1990, 7, 3),
                 "Katowice", "Krótka 7", "40-002", "500-200-200"),
        Employee("Tomasz", "Wójcik", date(2020, 1, 10), date(1995, 12, 25),
                 "Warszawa", "Polna 9", "00-003", "500-300-300"),
    ]

    students = [
        Student("Jan Kowalski", [70, 80, 65]),
        Student("Anna Nowak", [30, 45, 50]),
        Student("Ewa Mazur", [90, 85, 95]),
    ]

    order1 = Order(employees[0], students[0], [books[0], books[1]], date(2026, 10, 1))
    order2 = Order(employees[1], students[2], [books[2], books[3], books[4]], date(2026, 10, 5))

    print(order1)
    print()
    print(order2)