# PortablePlatform
Software used to run te portable platform (BaristaBot) using reactionware cartridges for the multi-step synthesis of organic molecules, oligopeptides and oligonucleotides (Software accompanying the publication "An autonomous portable platform for universal chemical synthesis" in Nature Chemistry.

Disclaimer: All libraries included here are sufficient to reproduce the results of this paper but lag behind the official versions that will be released in the near future.

![TOC](https://user-images.githubusercontent.com/66082892/167713065-17d0f00e-be48-4c45-879f-a1e9b85270f5.png)

## Authors

* J. Sebastián Manzano
* Wenduan Hou
* Sergey S. Zalesskiy
* Przemyslaw Frei
* Hsin Wang
* Philip J. Kitson
* Leroy Cronin
![Figure-5](https://user-images.githubusercontent.com/66082892/167724784-1d7d1438-ad05-4480-94d9-0faf6bb17868.png)

## Code
The following software are required to control the robot:

* Python >= 3.6 (Linux / Windows)
* XDL
* BaristabotXDL
* Chempiler
* ChemputerAPI
* SerialLawbare
* ccad
* Commanduino
* CommanduinoLabware

## Experiment files

All files used for each synthesis are located [here](Experiments). This includes:
* .xdl: platform independent file containing synthetic steps
* .xdlexe: platform dependent file containing synthetic steps
* .stl: reactionware cartrdiges used for the synthesis of the target molecule
* .json: graphical representation of the physical connections in the portable platform
* .py: file used to execute the auotmated synthesis

## Firmware

Firmware used for the Sensorhub can be found [here](Firmaware/sensorhub_firmware-v2/)

## Profile analysis

Pressure profile analysis for the synthesis of Nardil can be found [here](Software/profile_analysis/).

The anlaysis is based on calculating the Wesserstein Distance between new runs and a standarized profile pressure (average of three successful synthesis). The obtained metric can be used to determine if the reaction was successful, and to validate and assess failed experimental steps.

![Figure-5](https://user-images.githubusercontent.com/66082892/167724818-b84f7e00-fc0a-4898-ba24-ddecd3b0b39c.png)

