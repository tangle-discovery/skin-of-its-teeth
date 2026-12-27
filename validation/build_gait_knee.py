#!/usr/bin/env python3
"""gait_knee.csv from the CC0 dataset doi:10.5061/dryad.ns1rn8pqc (Zenodo 3986714). Usage: build_gait_knee.py Nuckols_PLoS_UpDown_Summary_Repo.mat  (needs scipy)"""
import sys, csv, pathlib, numpy as np, scipy.io as sio
S = sio.loadmat(sys.argv[1], squeeze_me=True, struct_as_record=False)["Summary"]
H = pathlib.Path(__file__).parent; rows = []; summ = []
g = lambda s, m, k: np.array(getattr(getattr(s, m), k), float)
for gait, cond, sp in [("walk","level",1.25),("walk","up15",1.25),("walk","up10",1.25),("walk","down10",1.25),("walk","down15",1.25),("run","level",2.25),("run","up10",2.25),("run","down10",2.25)]:
    K = getattr(getattr(S, gait), cond).KNEE
    a, m, sd, v, p = g(K,"Ang","Mn"), g(K,"Mom","Mn"), g(K,"Mom","SD"), g(K,"Vel","Mn"), g(K,"Pow","Mn")
    da = np.gradient(np.radians(a)); T = 100*float(da@v/(v@v))   # least squares: angle slope per 1% = v*T/100
    ind = g(K,"Mom","In")
    summ.append((gait, cond, sp, T, m.max(), np.nanmean(np.nanmax(ind,1)), np.nanmax(ind), np.nanmean(np.sqrt((ind**2).mean(1))), np.abs(v).max(), np.nanmean(np.nanmax(np.abs(g(K,"Pow","In")),1))))
    for i in range(101): rows.append([gait, cond, sp, i, round(a[i],2), round(v[i],3), round(m[i],4), round(sd[i],4), round(p[i],4)])
w = csv.writer(open(H/"gait_knee.csv","w",newline=""))
w.writerow("gait grade speed_m_s phase_pct_from_heel_strike knee_flexion_deg knee_flexion_velocity_rad_s knee_extension_moment_Nm_per_kg moment_sd_Nm_per_kg knee_power_W_per_kg".split()); w.writerows(rows)
print("gait grade speed stride_s(derived) peak_of_mean mean_of_individual_peaks highest_individual rms peak_speed mean_peak|P|")
for s in summ: print(*(x if isinstance(x,str) else round(float(x),3) for x in s))
