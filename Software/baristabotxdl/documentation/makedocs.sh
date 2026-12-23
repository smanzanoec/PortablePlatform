rm -r _build
sphinx-apidoc ../baristabotxdl -o baristabotxdl_autodoc  -e
make html
