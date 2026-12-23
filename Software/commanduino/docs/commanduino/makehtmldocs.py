import os


def main():
    os.system("make clean")  # noqa: DUO106 # nosec B605 B607
    os.system("make html")  # noqa: DUO106 # nosec B605 B607


if __name__ == "__main__":
    main()
