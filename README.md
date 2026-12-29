# Automated Distillation Column Design in DWSIM

**Python-based automation of rigorous distillation column design, simulation, tray hydraulics and preliminary economic analysis using DWSIM.**

## 1. Project Overview

This project automates the design and simulation of a distillation column using **DWSIM and Python**.

The program accepts feed conditions, component compositions and product separation specifications through terminal input. It then dynamically creates a DWSIM flowsheet, configures the required equipment and performs shortcut calculations followed by rigorous distillation column simulations.

The program searches for suitable column operating conditions and evaluates the design based on separation performance, energy requirements, tray hydraulics and preliminary economics.

The main objective is to reduce the manual effort involved in preliminary distillation column design and provide a systematic way to compare different operating conditions.

## 2. Features

### Feed and Separation Specifications
- Accepts feed temperature, pressure and molar flow rate.
- Allows the user to select components available in the DWSIM compound database.
- Accepts individual feed compositions.
- Allows selection of the desired product component.
- Accepts target product purity and required product flow rate.

### Dynamic Flowsheet Creation
- Creates a new DWSIM flowsheet directly through the Python automation interface.
- Adds the selected chemical compounds and Peng–Robinson property package.
- Creates and connects the required material and energy streams.
- Configures the shortcut and rigorous distillation columns programmatically.
- Runs calculations automatically without requiring manual flowsheet construction.

### Shortcut Distillation Calculations
- Identifies the light and heavy key components.
- Estimates the minimum number of theoretical stages.
- Calculates the minimum reflux ratio.
- Determines the approximate separation requirements for the rigorous column simulation.

### Rigorous Distillation Simulation
- Performs rigorous distillation column calculations using DWSIM.
- Searches different combinations of:
  - Number of stages
  - Reflux ratio
  - Feed stage
- Checks whether the specified product separation requirements are achieved.
- Evaluates the resulting column performance.

### Design Optimization

The program provides three design approaches:

1. **Minimum Stages:** Searches for a feasible design with a lower number of stages.
2. **Minimum Reflux:** Searches for a feasible operating reflux ratio using the shortcut minimum reflux estimate as the starting reference.
3. **Minimum Annual Cost:** Compares feasible designs based on preliminary annual cost calculations.

### Tray Hydraulics
- Estimates vapour and liquid traffic inside the column.
- Calculates tray flooding percentage.
- Evaluates weeping conditions.
- Estimates the required column diameter.
- Calculates tray pressure drop.
- Determines the required tray dimensions based on the hydraulic calculations.

### Stage Efficiency and Pressure Drop
- Estimates overall tray efficiency using the O'Connell correlation.
- Uses the estimated efficiency to relate theoretical and actual column stages.
- Calculates pressure drop across individual trays.
- Incorporates the estimated pressure drop into the column pressure profile and performs the column calculation again.

### Energy and Economic Analysis
- Calculates condenser and reboiler duties.
- Estimates column height and diameter.
- Performs preliminary cost comparisons between feasible designs.
- Evaluates the effect of operating conditions on energy requirements and estimated annual cost.

### Result Generation
- Displays the final column design and separation results in the terminal.
- Records simulation trial results in `trial_log.csv`.
- Generates `tradeoff_results.csv` when the minimum annual cost optimization option is selected.

## 3. Technologies Used

| Technology | Application |
|---|---|
| Python | Main programming language |
| DWSIM 10.3 | Process simulation |
| Python.NET | Communication between Python and DWSIM |
| NumPy | Numerical calculations |
| Pandas | Data handling and CSV generation |
| Peng–Robinson | Thermodynamic property package |

## 4. Project Workflow

The program follows the workflow below:

1. Collect feed conditions and component compositions.
2. Create a DWSIM flowsheet dynamically.
3. Add chemical compounds and the thermodynamic property package.
4. Create and connect the material and energy streams.
5. Configure the shortcut distillation column.
6. Calculate minimum stages and minimum reflux ratio.
7. Configure and simulate the rigorous distillation column.
8. Search different stage numbers, reflux ratios and feed-stage positions.
9. Calculate stage efficiency and tray hydraulics.
10. Estimate tray pressure drop and update the column pressure profile.
11. Recalculate and evaluate the column performance.
12. Compare feasible designs based on the selected optimization objective.
13. Display the final design and export the results.

## 5. Example Simulation

The following case demonstrates the separation of a benzene–toluene mixture.

### Feed Specifications

| Parameter | Value |
|---|---:|
| Feed temperature | 25 °C |
| Feed pressure | 1 atm |
| Feed flow rate | 100 mol/s |
| Benzene composition | 0.50 |
| Toluene composition | 0.50 |
| Desired component | Benzene |
| Target distillate purity | 99 mol% |
| Required product flow rate | 45 mol/s |

### Shortcut Calculation Results

| Parameter | Result |
|---|---:|
| Light key | Benzene |
| Heavy key | Toluene |
| Minimum stages | 7 |
| Minimum reflux ratio | 1.203 |
| Operating reflux ratio | 1.504 |
| R/Rmin | 1.25 |

### Final Rigorous Design Results

| Parameter | Result |
|---|---:|
| Number of stages | 38 |
| Feed stage | 24 |
| Global stage efficiency | 54.92% |
| Operating reflux ratio | 1.504 |
| Achieved benzene purity | 99.054 mol% |
| Benzene recovery | 89.15% |

### Energy Requirements

| Parameter | Result |
|---|---:|
| Condenser duty | 3423.59 kW |
| Reboiler duty | 4557.40 kW |

### Column Dimensions

| Parameter | Result |
|---|---:|
| Estimated column height | 24 m |
| Design diameter | 2.121 m |
| Maximum diameter before weeping | 2.225 m |
| Tray spacing | 0.6 m |

### Pressure Drop

| Parameter | Result |
|---|---:|
| Top pressure | 101325 Pa |
| Bottom pressure | 138309 Pa |
| Total column pressure drop | 36984 Pa |
| Average pressure drop per tray | 1027 Pa |

These results represent one simulation case. The final design depends on the feed conditions, separation specifications, thermodynamic model and selected optimization objective.

## 6. Installation and Requirements

### Prerequisites

- Windows operating system
- DWSIM 10.3 installed
- Python installed
- Python.NET compatible with the installed DWSIM .NET assemblies

### Install Python Libraries

Install the required Python packages:

```bash
pip install pythonnet numpy pandas
```

### Configure DWSIM

The program uses the DWSIM Automation Interface and loads the required DWSIM assemblies through Python.NET.

Make sure DWSIM is installed correctly and that the automation DLL is available in the DWSIM installation directory.

The program uses the local DWSIM installation to perform the process calculations.

### Run the Program

Clone the repository:

```bash
git clone https://github.com/YOUR_USERNAME/distillation-column-design-assistant.git
```

Navigate to the project directory:

```bash
cd distillation-column-design-assistant
```

Run the Python script:

```bash
python distillation_design_assistant.py
```

Enter the feed conditions, components and separation specifications when prompted.

**Note:** The program dynamically creates and calculates the flowsheet through the DWSIM Automation Interface. A prebuilt DWSIM flowsheet file is not required.

## 7. Output Files

### trial_log.csv

Contains the results recorded during the simulation and design search, allowing different trial conditions to be examined.

### tradeoff_results.csv

Generated when the minimum annual cost optimization option is selected. It contains the design comparison results used in the preliminary economic evaluation.

These files can be opened using Microsoft Excel or other spreadsheet applications for further analysis.

## 8. Limitations

- The accuracy of the simulation depends on the selected thermodynamic property package and its suitability for the chemical system.
- Shortcut calculations provide preliminary estimates and do not replace rigorous column simulation.
- The minimum reflux search uses the shortcut minimum reflux estimate as its starting reference; it should not be interpreted as an independently validated rigorous minimum reflux calculation.
- Tray hydraulic calculations are based on the correlations and design assumptions implemented in the program.
- Stage efficiency is estimated using an empirical correlation and may differ from actual industrial tray performance.
- Economic calculations are preliminary estimates and depend on the assumptions used for equipment and operating costs.
- The generated design is intended for preliminary engineering analysis and is not a substitute for detailed industrial design, mechanical design or vendor hydraulic validation.

## 9. Future Improvements

- Include additional thermodynamic property packages.
- Improve the tray hydraulic model and validation against established design methods.
- Include more detailed condenser and reboiler cost estimation.
- Extend the economic analysis to include additional operating and capital cost factors.
- Add graphical visualization of column temperature, composition and pressure profiles.
- Improve the design search using more advanced optimization algorithms.
- Add automatic saving and visualization of the generated DWSIM flowsheet.

## 10. Repository Structure

```text
distillation-column-design-assistant/
│
├── distillation_design_assistant.py
├── README.md
├── requirements.txt
├── LICENSE
│
├── screenshots/
│   ├── 01_input_specifications.png
│   ├── 02_shortcut_calculations.png
│   ├── 03_tray_hydraulics.png
│   ├── 04_final_design_results.png
│   ├── 05_economic_optimization.png
│   └── 06_exported_results.png
│
└── results/
    ├── trial_log.csv
    └── tradeoff_results.csv
```

*The screenshot and results folders should contain the corresponding files generated or captured from actual program runs.*

## 11. Author

**P Krishna Manudeep Reddy**

B.Tech – Chemical Engineering

National Institute of Technology, Warangal

## 12. License

This project is licensed under the MIT License. See the `LICENSE` file for details.
