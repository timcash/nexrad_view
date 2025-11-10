# pixi
1. use the following pixi commands to develop on the rover project with python
```sh
pixi run python <file_name>.py
```
2. add a package from conda
```sh
pixi add <package_name>
```
3. add a package from pypi
```sh
pixi add --pypi <package_name>
```

## Running the NEXRAD Download Code

### Run the test script
```sh
pixi run python test.py
```

### Run the main script directly
```sh
pixi run python nexrad.py <date> <radar_site> [output_dir]
```

Example:
```sh
pixi run python nexrad.py 2024-01-15 KTLX ./downloads
```