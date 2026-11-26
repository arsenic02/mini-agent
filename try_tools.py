from tools import run_tests, read_file

print(read_file("calc.py"))
print(run_tests())
print(read_file("../.env"))  # mora da baci ValueError