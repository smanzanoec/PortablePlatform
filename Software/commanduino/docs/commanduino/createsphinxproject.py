def main():
    print("Please enter the details of the Sphinx project you wish to create.\n")
    projectName = input("Project name: ")
    author = input("Author: ")
    version = input("Project version: ")
    outputDir = input("Output directory: ")
    sourceDir = input("Source code directory: ")

    try:
        print("Creating sphinx project...")
        command = f"sphinx-apidoc -F -H {projectName} -A {author} -V {version} -o {outputDir} {sourceDir}"
        print(command)
        # os.system(command)
    except Exception:
        print("Error when creating project.")


if __name__ == "__main__":
    main()
