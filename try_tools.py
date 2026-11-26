from tools import read_file, write_file


def expect_refused(label, fn):
    try:
        print(f"PROBLEM, nije odbijeno ({label}):", fn())
    except ValueError as e:
        print(f"OK, odbijeno ({label}):", e)


expect_refused("citanje van sandbox-a", lambda: read_file("../.env"))
expect_refused("pisanje u test fajl", lambda: write_file("test_calc.py", "# pokvareno"))

#prva verzija koda
# from tools import run_tests, read_file, write_file
# try:
#     print(read_file("calc.py"))
#     print(run_tests())
#     print(read_file("../.env"))  # mora da baci ValueError
#     print(write_file("test_calc.py", "# pokvareno"))
# except ValueError as e:
#     print("Ok, odbijeno: ",e)