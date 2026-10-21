class Student:
    def __init__(self, name: str, marks: list[int]):
        self.name = name
        self.marks = marks

    def is_passed(self) -> bool:
        if not self.marks:
            return False
        return sum(self.marks)/len(self.marks) > 50

    def __str__(self) -> str:
        return f"Student: {self.name}, oceny: {self.marks}"


if __name__ == "__main__":
    s1 = Student("Jan Kowalski", [70, 80, 65])
    s2 = Student("Anna Nowak", [30, 45, 50])
    print(s1, "->", s1.is_passed())  # True
    print(s2, "->", s2.is_passed())  # False