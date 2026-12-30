import os
import clr
import math
import pandas as pd
import numpy as np

dwsim_path = os.path.join(os.environ["LOCALAPPDATA"], "DWSIM")

os.environ["PATH"] = dwsim_path + os.pathsep + os.environ["PATH"]

clr.AddReference(os.path.join(dwsim_path, "DWSIM.Automation.dll"))

from DWSIM.Automation import Automation3
from DWSIM.Interfaces.Enums.GraphicObjects import ObjectType

aut = Automation3()

property_package = "Peng-Robinson (PR)"
Flowsheet = aut.CreateFlowsheet()
Flowsheet.CreateAndAddPropertyPackage(property_package)

# Rigorous column and its streams
feed = Flowsheet.AddObject(ObjectType.MaterialStream, 50, 200, "Feed").GetAsObject()
column = Flowsheet.AddObject(ObjectType.DistillationColumn, 300, 150, "Rigorous Column").GetAsObject()
distillate = Flowsheet.AddObject(ObjectType.MaterialStream, 550, 50, "Distillate").GetAsObject()
bottoms = Flowsheet.AddObject(ObjectType.MaterialStream, 550, 350, "Bottoms").GetAsObject()
cond_duty = Flowsheet.AddObject(ObjectType.EnergyStream, 550, 150, "Condenser Duty").GetAsObject()
reb_duty = Flowsheet.AddObject(ObjectType.EnergyStream, 550, 250, "Reboiler Duty").GetAsObject()

column.ConnectFeed(feed, column.Stages.Count // 2)
column.ConnectDistillate(distillate)
column.ConnectBottoms(bottoms)
column.ConnectCondenserDuty(cond_duty)
column.ConnectReboilerDuty(reb_duty)

# Shortcut column and its streams
shortcut_feed = Flowsheet.AddObject(ObjectType.MaterialStream, 50, 500, "S-Feed").GetAsObject()
shortcut_column = Flowsheet.AddObject(ObjectType.ShortcutColumn, 300, 450, "Shortcut Column").GetAsObject()
s_distillate = Flowsheet.AddObject(ObjectType.MaterialStream, 550, 450, "S-Distillate").GetAsObject()
s_bottoms = Flowsheet.AddObject(ObjectType.MaterialStream, 550, 600, "S-Bottoms").GetAsObject()
s_reb_duty = Flowsheet.AddObject(ObjectType.EnergyStream, 550, 700, "S-Reboiler Duty").GetAsObject()

Flowsheet.ConnectObjects(s_reb_duty.GraphicObject, shortcut_column.GraphicObject, 0, 1)
Flowsheet.ConnectObjects(shortcut_feed.GraphicObject, shortcut_column.GraphicObject, 0, 0)
Flowsheet.ConnectObjects(shortcut_column.GraphicObject, s_distillate.GraphicObject, 0, 0)
Flowsheet.ConnectObjects(shortcut_column.GraphicObject, s_bottoms.GraphicObject, 1, 0)

# Helper streams for property calculations
calc_stream = Flowsheet.AddObject(ObjectType.MaterialStream, 50, 750, "Calc-Stream").GetAsObject()
Liq_stream = Flowsheet.AddObject(ObjectType.MaterialStream, 250, 750, "Liq-Stream").GetAsObject()
Vap_stream = Flowsheet.AddObject(ObjectType.MaterialStream, 450, 750, "Vap-Stream").GetAsObject()


# Feed Properties
feed.Empty()
T = float(input("Enter the Feed Temperature(C):"))
P = float(input("Enter the Pressure(atm):"))
M = float(input("Enter the Molar Flow rate of Feed(mol/s):"))
T = T + 273.15
P = P * 101325
Top_Pressure = 101325  # Column operating Pressure (Pa) - fixed at 1 atm
feed.SetTemperature(T)
feed.SetPressure(P)
feed.SetMolarFlow(M)
shortcut_feed.SetTemperature(T)
shortcut_feed.SetPressure(Top_Pressure)
shortcut_feed.SetMolarFlow(M)
C = []
x = []

while True:
    C = []
    x = []
    while True:
        Compound = input("Enter Component:")
        X = float(input("Enter Composition:"))
        if X <= 0 or X > 1:
            print("Composition must be greater than 0 and at most 1.")
            continue
        C.append(Compound)
        x.append(X)
        total = sum(x)
        if math.isclose(total, 1.0, abs_tol=1e-6):
            break
        if total > 1.0:
            print("Total exceeds 1. Enter the composition again.")
            break
    if math.isclose(sum(x), 1.0, abs_tol=1e-6):
        break

for name in [str(k) for k in Flowsheet.SelectedCompounds.Keys]:
    if name not in C:
        print("Removing leftover compound:", name)
        Flowsheet.SelectedCompounds.Remove(name)

existing = [str(k) for k in Flowsheet.SelectedCompounds.Keys]
for compound in C:
    if compound not in existing:
        print("Adding:", compound)
        Flowsheet.AddCompound(compound)
bps = {}

for name, compound in Flowsheet.SelectedCompounds.items():
    bps[name] = compound.Normal_Boiling_Point

lightest = None
for name in bps:
    if lightest is None or bps[name] < bps[lightest]:
        lightest = name
heaviest = None
for name in bps:
    if heaviest is None or bps[name] > bps[heaviest]:
        heaviest = name

for ms in (feed, distillate, bottoms, shortcut_feed, calc_stream, s_bottoms, s_distillate, Liq_stream, Vap_stream):
    for phase in ms.Phases.Values:
        phase.Compounds.Clear()
    Flowsheet.AddCompoundsToMaterialStream(ms)

# Desired Separation and Desired Component
component = input("Enter the Desired Component:")
if component not in C:
    raise ValueError("Desired component is not in the feed.")
desired_purity = float(input("Enter the desired purity(%):"))
Product_flow = float(input("Enter the Product Flow rate required(mol/s):"))

for i in range(len(C)):
    MolarFlow = x[i] * M
    if C[i] == component:
        Feed_fraction = x[i]
    feed.SetOverallCompoundMolarFlow(C[i], MolarFlow)
    shortcut_feed.SetOverallCompoundMolarFlow(C[i], MolarFlow)
    calc_stream.SetOverallCompoundMolarFlow(C[i], MolarFlow)
    Liq_stream.SetOverallCompoundMolarFlow(C[i], MolarFlow)
    Vap_stream.SetOverallCompoundMolarFlow(C[i], MolarFlow)


print("Flow(mol/s) =", feed.GetMolarFlow())
print("Composition =", list(feed.GetOverallComposition()))

if not 0 < Product_flow < M:
    raise ValueError("Product flow must be between 0 and feed flow.")
desired_purity = desired_purity / 100

if Product_flow * desired_purity >= M * Feed_fraction:
    raise ValueError("Required Flow is Greater than Supplied flow")

desired_product = component
best_purity = desired_purity

if desired_product not in bps:
    raise ValueError("Desired component is not in the feed.")
if desired_product == lightest:
    product = "distillate"
    Bottom_flow = M - Product_flow
    column.SetReboilerSpec("Product Molar Flow Rate", Bottom_flow, "mol/s")
elif desired_product == heaviest:
    product = "bottoms"
    Bottom_flow = Product_flow
    column.SetReboilerSpec("Product Molar Flow Rate", Bottom_flow, "mol/s")
else:
    product = input("Enter the location of desired product(distillate/bottoms):").strip().lower()
    if product == "distillate":
        Bottom_flow = M - Product_flow
        column.SetReboilerSpec("Product Molar Flow Rate", Bottom_flow, "mol/s")
    else:
        Bottom_flow = Product_flow
        column.SetReboilerSpec("Product Molar Flow Rate", Bottom_flow, "mol/s")

if product not in ("distillate", "bottoms"):
    raise ValueError("Enter distillate or bottoms.")

# Getting the Minimum reflux and Minimum stages required from shortcut column
sorted_comp = sorted(bps, key=bps.get)
product_index = sorted_comp.index(desired_product)
if desired_product == sorted_comp[0]:
    light_key = sorted_comp[0]
    heavy_key = sorted_comp[1]
elif desired_product == sorted_comp[-1]:
    light_key = sorted_comp[-2]
    heavy_key = sorted_comp[-1]
else:
    if product == "distillate":
        light_key = desired_product
        heavy_key = sorted_comp[product_index + 1]
    else:
        light_key = sorted_comp[product_index - 1]
        heavy_key = desired_product

# Feed fraction of each component
z = {}
for i in range(len(C)):
    z[C[i]] = x[i]

# Distillate and bottoms flows (same split as the rigorous column)
if product == "distillate":
    D = Product_flow
else:
    D = M - Product_flow
B = M - D

# Components lighter than the light key go to the distillate,
# components heavier than the heavy key go to the bottoms
lighter = 0
heavier = 0
for c in sorted_comp:
    if bps[c] < bps[light_key]:
        lighter = lighter + z[c] * M
    elif bps[c] > bps[heavy_key]:
        heavier = heavier + z[c] * M

# Composition of the key components in each product
if product == "distillate":
    lk_D = D * desired_purity
    hk_D = D - lighter - lk_D
    lk_B = M * z[light_key] - lk_D
else:
    hk_B = B * desired_purity
    lk_B = B - heavier - hk_B
    hk_D = M * z[heavy_key] - hk_B

x_hk_D = hk_D / D  # heavy key fraction in distillate
x_lk_B = lk_B / B  # light key fraction in bottoms

if x_hk_D < 0 or x_lk_B < 0:
    raise ValueError("Specification is not possible with the given product flow and purity.")
if x_hk_D < 1e-6:
    x_hk_D = 1e-6
if x_lk_B < 1e-6:
    x_lk_B = 1e-6

shortcut_column.m_lightkey = light_key
shortcut_column.m_heavykey = heavy_key

print("Shortcut Light Key:", shortcut_column.m_lightkey)
print("Shortcut Heavy Key:", shortcut_column.m_heavykey)

shortcut_column.SetPropertyValue("PROP_SC_1", x_hk_D)
shortcut_column.SetPropertyValue("PROP_SC_2", x_lk_B)
shortcut_column.SetPropertyValue("PROP_SC_3", Top_Pressure)  # condenser pressure
shortcut_column.SetPropertyValue("PROP_SC_4", Top_Pressure)  # reboiler pressure
print("Shortcut spec: heavy key in distillate =", x_hk_D, ", light key in bottoms =", x_lk_B)
errors = aut.CalculateFlowsheet2(Flowsheet)
if errors is not None:
    for e in errors:
        print("DWSIM Error:", e.Message)
q=(shortcut_column.GetPropertyValue("PROP_SC_8")-shortcut_column.GetPropertyValue("PROP_SC_9"))/M

shortcut_feed.SetFlashSpec("PVF")
shortcut_feed.SetPropertyValue("PROP_MS_27",0.0)
errors = aut.CalculateFlowsheet2(Flowsheet)
Nmin_exact = shortcut_column.GetPropertyValue("PROP_SC_6")

min_stages = int(Nmin_exact)
print("Minimum Stages required =", min_stages)

def rmin_multi(alpha, z, xD, q, lk):
    lo, hi = 1 + 1e-9, alpha[lk] - 1e-9
    for _ in range(100):
        th = (lo + hi) / 2
        f = sum(alpha[c]*z[c]/(alpha[c]-th) for c in z) - (1-q)
        lo, hi = (th, hi) if f < 0 else (lo, th)
    return sum(alpha[c]*xD[c]/(alpha[c]-th) for c in z) - 1

K = {c: shortcut_feed.GetPropertyValue("PROP_MS_106/" + c) /
        shortcut_feed.GetPropertyValue("PROP_MS_108/" + c) for c in z}
alpha = {c: K[c] / K[heavy_key] for c in z}

# distillate composition
xD = {c: 0.0 for c in z}            # heavier than heavy key stay at 0
for c in z:
    if bps[c] < bps[light_key]:
        xD[c] = z[c] * M / D
xD[light_key] = (D - lighter) / D - x_hk_D
xD[heavy_key] = x_hk_D

print("alpha:", alpha)
print("xD:", xD)
Rmin = rmin_multi(alpha, z, xD, q, light_key)

if math.isnan(Rmin) or math.isnan(Nmin_exact):
    raise RuntimeError("Shortcut column calculation failed. Check the DWSIM errors above.")
print("Minimum Reflux =", Rmin)

#Constants and Assumptions
hole_fraction = 0.10   # For Weeping
last_E0 = 0            # efficiency of the latest run_column call
trial_log = []
drop_tol = 3

# Cost data - illustrative, replace with values you can justify
steam_cost = 0.03      # $ per kWh of reboiler heat (typical range about 0.03-0.05)
cw_cost = 0.0015       # $ per kWh of condenser heat removed
operating_hours = 8000  # hours per year
cw_in = 30 + 273.15    # K
cw_out = 40 + 273.15
U_cond = 800           # W/m2K
U_reb = 1000
steam_T = 159 + 273.15
annual_factor = 0.2
f_column = 4           # installation factors (assumed)
f_hx = 3.5
t_shell = 0.012        # m
# Equipment cost correlations are on a US Gulf Coast, Jan 2010 basis (CEPCI = 532.9)
cepci_base = 532.9
cepci_now = 800        # ESTIMATE - replace with the latest published CEPCI
cost_scale = cepci_now / cepci_base


def Product_location(product):
    purity = 0
    if product == "distillate":
        names = distillate.GetCompoundNames()
        composition = distillate.GetOverallComposition()
        print("Distillate Composition:")
        for i in range(len(names)):
            if names[i] == desired_product:
                purity = composition[i]
                print(desired_product, ":", purity)
    else:
        compounds = bottoms.GetCompoundNames()
        comp = bottoms.GetOverallComposition()
        print("Bottom Product Composition:")
        for i in range(len(compounds)):
            if compounds[i] == desired_product:
                purity = comp[i]
                print(desired_product, ":", purity)
    return purity


# Sets the column, solves, and returns True only if it solved without errors
def solve_column(stages, reflux, feed_stage):
    if column.Stages.Count != stages:
        column.SetNumberOfStages(stages)
    column.TraySpacing = 0.6
    column.SetPropertyValue("Condenser_Specification_Value", reflux)
    column.SetStreamFeedStage(feed, feed_stage)

    errors = aut.CalculateFlowsheet2(Flowsheet)
    failed = errors is not None and errors.Count > 0
    if failed or not column.Calculated:
        print("Column Not Converged:", column.ErrorMessage)
        if errors is not None:
            for e in errors:
                print(e.Message)
        return False
    return True


def Calculate_Efficiency(stages, reflux, calc_feed_stage):
    solve_column(stages, reflux, calc_feed_stage)
    if not solve_column(stages, reflux, calc_feed_stage):
        return None
    Top_Temp = distillate.GetPropertyValue("PROP_MS_0")
    Bottom_Temp = bottoms.GetPropertyValue("PROP_MS_0")
    Top_P = distillate.GetPropertyValue("PROP_MS_1")
    Bottom_P = bottoms.GetPropertyValue("PROP_MS_1")

    # Calculating O'Connel Global Stage Efficiency
    T_avg = 0.5 * (Top_Temp + Bottom_Temp)
    P_avg = 0.5 * (Top_P + Bottom_P)
    calc_stream.SetPropertyValue("PROP_MS_0", T_avg)
    calc_stream.SetPropertyValue("PROP_MS_1", P_avg)
    calc_stream.Calculate(True, True)
    Vis_avg = calc_stream.GetPropertyValue("PROP_MS_38")
    K_lk = calc_stream.GetPropertyValue("PROP_MS_106/" + light_key) / calc_stream.GetPropertyValue(
        "PROP_MS_108/" + light_key)
    K_hk = calc_stream.GetPropertyValue("PROP_MS_106/" + heavy_key) / calc_stream.GetPropertyValue(
        "PROP_MS_108/" + heavy_key)
    Alpha_avg = K_lk / K_hk
    E0 = 0.503 * ((Vis_avg * 1000 * Alpha_avg) ** (-0.226))
    return E0


def Flooding(solution, stages):
    D_req = []
    Rates = []
    # Only the trays between the condenser and the reboiler are sized
    for i in range(1, stages - 1): 
        T = solution.StageTemps[i].Value
        L = solution.LiqMolarFlows[i].Value
        V = solution.VapMolarFlows[i].Value
        Liq_stream.SetTemperature(T)
        Vap_stream.SetTemperature(T)
        Liq_stream.SetMolarFlow(1)
        Vap_stream.SetMolarFlow(1)
        stage = column.Stages[i]
        Liq_stream.SetPressure(stage.P)
        Vap_stream.SetPressure(stage.P)
        MW_liq, MW_vap = 0, 0

        for key, value in solution.LiqCompositions[i].items():
            Liq_stream.SetOverallCompoundMolarFlow(key, value.Value)
            MW_liq += value.Value * Flowsheet.SelectedCompounds[key].Molar_Weight / 1000

        for key, value in solution.VapCompositions[i].items():
            Vap_stream.SetOverallCompoundMolarFlow(key, value.Value)
            MW_vap += value.Value * Flowsheet.SelectedCompounds[key].Molar_Weight / 1000

        Liq_stream.Calculate(True, True)
        Vap_stream.Calculate(True, True)

        Mass_flow_L = L * MW_liq
        Mass_flow_V = V * MW_vap
        column.TraySpacing = 0.6
        TS = 600  # in mm
        Liq_density = Liq_stream.GetPropertyValue("PROP_MS_48")
        Vap_density = Vap_stream.GetPropertyValue("PROP_MS_12")
        sigma = Liq_stream.Phases[1].Properties.surfaceTension

        if Vap_density <= 0 or Liq_density <= 0 or Mass_flow_V <= 0:
            print("Bad stage:", i, Vap_density, Liq_density, Mass_flow_V)
            return [], []

        F_LV = (Mass_flow_L / Mass_flow_V) * ((Vap_density / Liq_density) ** 0.5)

        C = 0.0105 + (8.127e-4 * (TS ** 0.755)) * (np.exp(-1.463 * (F_LV ** 0.842)))
        uf = C * ((sigma * 1000 / 20) ** 0.2) * (((Liq_density - Vap_density) / Vap_density) ** 0.5)

        Qv = Mass_flow_V / Vap_density
        D_req.append(math.sqrt(4 * Qv / (math.pi * 0.8 * 0.88 * uf)))
        Rates.append((i, Qv, uf, Vap_density, Liq_density, Mass_flow_L))

    return D_req, Rates


def Tray_Pd(uh, how, Liq_density, Vap_density, hw=50, CO=0.84):
    hd = 51 * (uh / CO) ** 2 * (Vap_density / Liq_density)
    hr = 12.5e3 / Liq_density
    return (hd + hw + how + hr) * Liq_density * 9.81 / 1000


def Weeping(D_req, Rates):
    global hole_fraction
    D_column = max(D_req)
    A = (math.pi * D_column ** 2) / 4
    An = A - 0.12 * A
    Aa = 0.76 * A
    dh = 5  # hole diameter in mm

    # Hole area fraction: the largest value that keeps every tray at
    # uh >= 1.1 * uh_min at 70% turndown, limited to 5-15% of the active area
    hole_fraction = min(0.7 * Qv / ((30 - 0.90 * (25.4 - dh)) / rv ** 0.5) / 1.1
                        for i, Qv, uf, rv, rl, Lm in Rates) / Aa
    hole_fraction = min(max(hole_fraction, 0.05), 0.15)

    D_weep = []
    tray_results = []
    Pressure_Drop = []
    how = 0
    for i, Qv, uf, rv, rl, Lm in Rates:
        stage = column.Stages[i]
        stage.TotalHoleArea = hole_fraction * Aa
        stage.DowncomerLength = 0.76 * D_column
        stage.DowncomerArea = 0.12 * A
        stage.DowncomerHeight = 0.05
        u_actual = Qv / An

        uh = 0.7 * Qv / stage.TotalHoleArea  # hole velocity at 70% turndown
        how = 750 * (0.7 * Lm / (rl * stage.DowncomerLength)) ** (2 / 3)
        how_max = 750 * (Lm / (rl * stage.DowncomerLength)) ** (2 / 3)  # full rate
        uh_min = (30 - 0.90 * (25.4 - dh)) / rv ** 0.5
        Ah_max = 0.7 * Qv / uh_min
        D_weep.append(math.sqrt(4 * Ah_max / (math.pi * hole_fraction * 0.76)))
        # Pressure drop is calculated at the full vapour and liquid rates
        Pd = Tray_Pd(Qv / stage.TotalHoleArea, how_max, rl, rv)
        Pressure_Drop.append(Pd)
        if uh > uh_min:
            status = "Ok"
        else:
            status = "Weeping"
        tray_results.append([i + 1, u_actual / uf * 100, uh, uh_min, status, Pd])
    return D_weep, tray_results, how, D_column, Pressure_Drop


# Runs the column with efficiency and tray pressure drop applied.
# Returns True only if every step gave a valid solution.
def run_column(stages, reflux, feed_stage):
    global last_E0
    if column.Stages.Count != stages:
        column.SetNumberOfStages(stages)
    column.ColumnPressureDrop = 0.0
    for i in range(stages):
        column.Stages[i].P = Top_Pressure

    last_E0 = Calculate_Efficiency(stages, reflux, feed_stage)
    if not column.Calculated:
        return False
    column.SetPropertyValue("Global_Stage_Efficiency", last_E0)

    solution = column.GetLastSolution()
    for i in range(stages):
        if solution.VapMolarFlows[i].Value <= 0:
            print("Invalid solution at:", i, " stage")
            return False
    D_req, Rates = Flooding(solution, stages)
    if len(Rates) == 0:
        print("Invalid column solution at", stages, "stages")
        return False
    PD = Weeping(D_req, Rates)[4]

    # Apply cumulative pressure drop from top to bottom
    pressure = Top_Pressure
    for i in range(1, stages - 1):
        pressure += PD[i - 1]
        column.Stages[i].P = pressure
    column.Stages[stages - 1].P = pressure
    column.ColumnPressureDrop = pressure - Top_Pressure
    return solve_column(stages, reflux, feed_stage)


# Tries the feed stages around the Kirkbride estimate for a given number of stages and reflux
def search_feed_stage(stages, reflux):
    print("Testing Stage:", stages)

    conv_started = False
    Failure_count = 0
    best_purity = 0
    best_feed_stage = None
    prev_feed_purity = 0
    drop_count = 0
    D_max = 0
    D_column = 0
    tray_results = []

    # Kirkbride estimate of the feed stage, with a window of +-4 stages around it
    r = ((z[heavy_key] / z[light_key]) * (x_lk_B / x_hk_D) ** 2 * (B / D)) ** 0.206
    guess = min(max(int(stages * r / (1 + r) + 0.5), 1), stages - 2)
    first_feed_stage = max(1, guess - 8)
    last_feed_stage = min(stages - 2, guess + 4)

    for feed_stage in range(first_feed_stage, last_feed_stage + 1):
        print("Testing Feed Stage:", feed_stage + 1)
        converged = run_column(stages, reflux, feed_stage)
        trial_log.append([reflux, stages, feed_stage + 1, converged, None])
        if not converged:
            Failure_count += 1
            if conv_started and Failure_count >= 2:
                print("Stopping feed-stage search.")
                break
            continue

        D_req, Rates = Flooding(column.GetLastSolution(), stages)
        if len(Rates) == 0:
            print("Invalid final solution at", stages, "stages")
            trial_log[-1][3] = False
            Failure_count += 1
            if conv_started and Failure_count >= 2:
                print("Stopping feed-stage search.")
                break
            continue
        D_weep, tray_results, how, D_column, PD = Weeping(D_req, Rates)
        D_max = min(D_weep)
        Failure_count = 0
        conv_started = True
        purity = Product_location(product)
        trial_log[-1][4] = purity
        if purity >= best_purity:
            best_purity = purity
            best_feed_stage = feed_stage + 1
        # Stop after purity has dropped more than drop_tol times
        if purity < prev_feed_purity:
            print("Purity dropped in feed stage")
            drop_count += 1
            if drop_count > drop_tol:
                print("Tolerance Reached.Dropping feed stage search")
                break

        prev_feed_purity = purity

    if best_feed_stage is not None:
        at_low_edge = best_feed_stage == first_feed_stage + 1 and first_feed_stage > 1
        at_high_edge = best_feed_stage == last_feed_stage + 1 and last_feed_stage < stages - 2
        if at_low_edge or at_high_edge:
            print("Warning: best feed stage is at the edge of the search window")

    return best_purity, best_feed_stage, last_E0, D_max, tray_results, D_column


# Finds the fewest stages (up to 'upper') that reach the desired purity at this reflux.
# Purity rises with the number of stages, so the stage count is found by bisection.
def min_stages_opt(reflux, upper):
    top = search_feed_stage(upper, reflux)
    if top[0] < desired_purity:
        return None, None
    found = (upper, top)
    lo, hi = first_stage, upper - 1
    while lo <= hi:
        mid = (lo + hi) // 2
        #warm_up(mid, reflux)
        out = search_feed_stage(mid, reflux)
        if out[1] is None:
            print("No converged trial at", mid, "stages")
        if out[0] >= desired_purity:
            found = (mid, out)
            hi = mid - 1
        else:
            lo = mid + 1
    return found


def Balances():
    names = list(feed.GetCompoundNames())
    mw = {n: Flowsheet.SelectedCompounds[n].Molar_Weight / 1000 for n in names}  # kg/mol

    def comp_flows(s):
        n = s.GetMolarFlow()
        comp = s.GetOverallComposition()
        return {names[i]: n * comp[i] for i in range(len(names))}

    F, Dd, Bb = comp_flows(feed), comp_flows(distillate), comp_flows(bottoms)

    print("\n--- Balances (solver consistency check) ---")
    mol_in, mol_out = sum(F.values()), sum(Dd.values()) + sum(Bb.values())
    mass_in = sum(F[n] * mw[n] for n in names)
    mass_out = sum((Dd[n] + Bb[n]) * mw[n] for n in names)
    print("Total mol/s  in:", mol_in, " out:", mol_out,
          " gap %:", 100 * (mol_out - mol_in) / mol_in)
    print("Total kg/s   in:", mass_in, " out:", mass_out,
          " gap %:", 100 * (mass_out - mass_in) / mass_in)
    for n in names:
        print(n, "mol/s  in:", F[n], " out:", Dd[n] + Bb[n])

    EN = "PROP_MS_154"  # energy flow of a material stream (kW)
    e_in = feed.GetPropertyValue(EN) + abs(column.GetPropertyValue("PROP_DC_6"))
    e_out = (distillate.GetPropertyValue(EN) + bottoms.GetPropertyValue(EN)
             + abs(column.GetPropertyValue("PROP_DC_5")))
    print("Energy kW    in:", e_in, " out:", e_out,
          " gap %:", 100 * (e_out - e_in) / abs(e_in))


# Choosing the Required Optimization
optimization = input(
    "Choose optimization:\n"
    "1. Minimum Stages\n"
    "2. Minimum Reflux\n"
    "3. Minimum Annual Cost\n"
    "Enter choice: "
)

reflux_start = Rmin
reflux = 1.05* reflux_start
max_reflux = 2.5 * Rmin
reflux_step = 0.05 * Rmin
max_stages = 40
E0_guess = 0.8  # deliberately high so the lower bound on stages stays safe
first_stage = max(4, int(Nmin_exact / E0_guess))  # SetNumberOfStages needs more than 3
purity_achieved = 0
stage_achieved = 0
feed_stage_achieved = 0
reflux_achieved = 0
E0_achieved = 0
solution_found = False

# Iterates the Reflux first and then Stages
if optimization == "1":
    for stages in range(first_stage, max_stages + 1):
        reflux = reflux_start
        while reflux <= max_reflux:
            print("Testing Reflux =", reflux)
            best_purity, best_feed_stage, E0, D_max, tray_results, D_column = search_feed_stage(stages, reflux)

            if best_purity >= desired_purity:
                purity_achieved = best_purity
                feed_stage_achieved = best_feed_stage
                stage_achieved = stages
                reflux_achieved = reflux
                E0_achieved = E0
                solution_found = True
                break

            reflux += reflux_step
        if solution_found:
            break

# Iterates the Reflux first, with the fewest stages found by bisection at each reflux
elif optimization == "2":
    while reflux <= max_reflux and not solution_found:
        print("Testing Reflux =", reflux)
        stages, out = min_stages_opt(reflux, max_stages)
        if stages is not None:
            best_purity, best_feed_stage, E0, D_max, tray_results, D_column = out
            purity_achieved = best_purity
            feed_stage_achieved = best_feed_stage
            stage_achieved = stages
            reflux_achieved = reflux
            E0_achieved = E0
            solution_found = True
        else:
            reflux += reflux_step

# Minimum Cost design optimization
elif optimization == "3":
    results = []
    last_stages = max_stages


    def Capital(a, b, n, S):
        return a + b * (S ** n)


    while reflux <= max_reflux:
        print("Testing Reflux =", reflux)
        stages, out = min_stages_opt(reflux, last_stages)

        if stages is None:
            print("No design found at this reflux within", last_stages, "stages")
            reflux += reflux_step
            continue

        best_purity, best_feed_stage, E0, D_max, tray_results, D_column = out
        # run the best design once more to read duties and size
        if run_column(stages, reflux, best_feed_stage - 1):
            Reboiler_Heat_Duty = column.GetPropertyValue("PROP_DC_6")
            Condenser_Heat_Duty = column.GetPropertyValue("PROP_DC_5")
            Estimated_Height = column.GetPropertyValue("Estimated Height") / 1000
            D_req, Rates = Flooding(column.GetLastSolution(), stages)
            D_design = max(D_req)  # diameter from the tray hydraulics
            Top_Temp = distillate.GetPropertyValue("PROP_MS_0")
            Bottom_Temp = bottoms.GetPropertyValue("PROP_MS_0")
            dT1 = Top_Temp - cw_in
            dT2 = Top_Temp - cw_out
            dT_reb = steam_T - Bottom_Temp
            if dT2 <= 0 or dT_reb <= 0:
                print("Utility temperatures do not work for this design (condenser or reboiler dT <= 0). Skipped.")
            else:
                if abs(dT1 - dT2) < 1e-9:
                    LMTD = dT1
                else:
                    LMTD = (dT1 - dT2) / (math.log(dT1 / dT2))

                A_cond = abs(Condenser_Heat_Duty) * 1000 / (U_cond * LMTD)
                A_reb = abs(Reboiler_Heat_Duty) * 1000 / (U_reb * dT_reb)
                shell_mass = math.pi * D_design * Estimated_Height * t_shell * 7850  # Carbon Steel Density=7850kg/m3
                # Check these ranges against the table in your cost source
                if not 160 <= shell_mass <= 250000:
                    print("Warning: shell mass", shell_mass, "kg is outside the correlation range")
                if not (10 <= A_cond <= 1000 and 10 <= A_reb <= 1000):
                    print("Warning: heat exchanger area is outside the correlation range:",
                          A_cond, A_reb, "m2")
                shell_cost = Capital(11600, 34, 0.85, shell_mass) * cost_scale
                Trays_cost = (stages - 2) * Capital(130, 440, 1.8, D_design) * cost_scale
                Condenser_cost = Capital(32000, 70, 1.2, A_cond) * cost_scale
                Reboiler_cost = Capital(32000, 70, 1.2, A_reb) * cost_scale
                energy_cost = (abs(Reboiler_Heat_Duty) * steam_cost + abs(
                    Condenser_Heat_Duty) * cw_cost) * operating_hours
                capital_cost = ((shell_cost + Trays_cost) * f_column + (
                        Condenser_cost + Reboiler_cost) * f_hx) * annual_factor
                total_cost = energy_cost + capital_cost

                results.append([reflux, reflux / Rmin, stages, best_feed_stage, E0, best_purity,
                                Condenser_Heat_Duty, Reboiler_Heat_Duty, Estimated_Height,
                                D_design, energy_cost, capital_cost, total_cost])
                last_stages = stages

        reflux += reflux_step

    if len(results) > 0:
        columns = ["Reflux", "R/Rmin", "Stages", "FeedStage", "Global Stage Efficiency", "Purity", "CondenserDuty_kW",
                   "ReboilerDuty_kW",
                   "Height_m", "Diameter_m", "Energy_$/yr", "Capital_$/yr", "Total_$/yr"]
        results_df = pd.DataFrame(results, columns=columns)
        results_df["Rmin_shortcut"] = Rmin
        results_df["Nmin_shortcut"] = Nmin_exact

        print(results_df[["Reflux", "R/Rmin", "Stages", "FeedStage", "Purity", "Total_$/yr"]])
        results_df.to_csv("tradeoff_results.csv", index=False)

        best = results_df.loc[results_df["Total_$/yr"].idxmin()]
        reflux_achieved = best["Reflux"]
        stage_achieved = int(best["Stages"])
        feed_stage_achieved = int(best["FeedStage"])
        purity_achieved = best["Purity"]
        E0_achieved = best["Global Stage Efficiency"]
        solution_found = True

else:
    raise ValueError("Invalid optimization method")

# Saving every tested trial
trial_log_df = pd.DataFrame(trial_log, columns=["Reflux", "Stages", "FeedStage", "Converged", "Purity"])
trial_log_df.to_csv("trial_log.csv", index=False)

if not solution_found:
    print("Desired purity was not achieved within the specified reflux range.")
    print("Reflux Tested Up To =", max_reflux)
    raise SystemExit

# Recalculate the selected design and its hydraulics
if not run_column(stage_achieved, reflux_achieved, feed_stage_achieved - 1):
    raise RuntimeError("Final design did not converge.")
E0_achieved = last_E0
purity_achieved = Product_location(product)

solution = column.GetLastSolution()
D_req, Rates = Flooding(solution, stage_achieved)
D_weep, tray_results, how, D_column, PD = Weeping(D_req, Rates)
D_max = min(D_weep)

print("\n----- FINAL RESULT -----")

print("\n--- Design ---")
print("Light key / Heavy key:", light_key, "/", heavy_key)
print("Minimum Reflux (Rmin):", Rmin)
print("Minimum Stages (Nmin):", Nmin_exact)
print("Operating Reflux:", reflux_achieved)
print("R/Rmin:", reflux_achieved / Rmin)
print("Number of Stages:", stage_achieved)
print("Feed Stage:", feed_stage_achieved)
print("Global Stage Efficiency:", E0_achieved)

print("\n--- Separation ---")
print("Desired Component:", desired_product, "in", product)
print("Desired Purity (mol %):", desired_purity * 100)
print("Achieved Purity (mol %):", purity_achieved * 100)
product_stream = distillate if product == "distillate" else bottoms
recovery = purity_achieved * product_stream.GetMolarFlow() / (M * z[desired_product])
print("Recovery (%):", recovery * 100)

print("\n--- Energy ---")
print("Condenser Duty (kW):", abs(column.GetPropertyValue("PROP_DC_5")))
print("Reboiler Duty (kW):", abs(column.GetPropertyValue("PROP_DC_6")))

print("\n--- Column Size ---")
print("Estimated Height (m):", column.GetPropertyValue("Estimated Height") / 1000)
print("Design Diameter (m):", D_column)
print("Maximum Diameter before weeping (m):", D_max)
print("Tray Spacing (m):", column.TraySpacing)

print("\n--- Tray Dimensions ---")
tray = column.Stages[1]
print("Total Hole Area(m2):", tray.TotalHoleArea)
print("Downcomer Length(m):", tray.DowncomerLength)
print("Downcomer Area(m2):", tray.DowncomerArea)
print("Downcomer Height(m):", tray.DowncomerHeight)
print("Hole diameter(mm):", 5)
print("Hole Area / Active Area:", hole_fraction)

print("\n--- Pressure Drop ---")
total_dp = column.ColumnPressureDrop
print("Top Pressure (Pa):", Top_Pressure)
print("Bottom Pressure (Pa):", Top_Pressure + total_dp)
print("Total Column Pressure Drop (Pa):", total_dp)
print("Average per Tray (Pa):", total_dp / (stage_achieved - 2))

print("\n--- Tray Hydraulics ---")
tray_df = pd.DataFrame(tray_results, columns=["Stage", "Flooding_%", "uh", "uh_min", "Status", "dP_Pa"])
print(tray_df.to_string(index=False))

if optimization == "3":
    print("\n--- Annual Cost ---")
    print("Energy ($/yr):", best["Energy_$/yr"])
    print("Annualised Capital ($/yr):", best["Capital_$/yr"])
    print("Total ($/yr):", best["Total_$/yr"])
    print("Cost basis: US Gulf Coast Jan 2010 (CEPCI", cepci_base, ") scaled to CEPCI", cepci_now)

Balances()

print("Calculation finished")