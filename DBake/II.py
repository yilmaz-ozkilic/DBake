import pandas as pd
import numpy as np
import argparse
#
argParser = argparse.ArgumentParser()
argParser.add_argument("-o", "--Oes", help="The original coordinate file")
argParser.add_argument("-n", "--Nes", help="The new coordinate file")
argParser.add_argument("-0", "--X0", help="The reference coordinates", type=int)
argParser.add_argument("-1", "--X1", help="The first coordinates", type=int)
argParser.add_argument("-2", "--X2", help="The second coordinates", type=int)
argParser.add_argument("-3", "--X3", help="The third coordinates", type=int)
args=argParser.parse_args()
O=args.Oes
N=args.Nes
X0=args.X0
X1=args.X1
X2=args.X2
X3=args.X3
#
df_coords_OLD = pd.read_csv(O, sep='\\s+',  header=None, names=["X","Y","Z"])
coords_OLD = df_coords_OLD.to_numpy()
origin_OLD = coords_OLD[X0-1]
coords_shift_OLD = coords_OLD - origin_OLD
angular_basis = [X1-1, X2-1, X3-1]
print(angular_basis)
A_OLD = coords_shift_OLD[angular_basis]
print(A_OLD)
v1_OLD = A_OLD[0]
r_v1_OLD = np.linalg.norm(v1_OLD)
v1_H_OLD = v1_OLD.copy()
v1_H_OLD[0] = v1_OLD[0]- r_v1_OLD
v1_H_OLD = v1_H_OLD/2
r_v1_H_OLD = np.linalg.norm(v1_H_OLD)
v1_H_OLD = v1_H_OLD/r_v1_H_OLD
I_3 = np.identity(3)
U_1_OLD = np.outer(v1_H_OLD.T, v1_H_OLD)
Q_1_OLD = I_3 - 2 * U_1_OLD
L_1_OLD = A_OLD @ Q_1_OLD
S_OLD = L_1_OLD[1:3, 1:3]
w1_OLD = S_OLD[0]
r_w1_OLD = np.linalg.norm(w1_OLD)
w1_H_OLD = w1_OLD.copy()
w1_H_OLD[0] = w1_OLD[0]- r_w1_OLD
w1_H_OLD = w1_H_OLD/2
r_w1_H_OLD = np.linalg.norm(w1_H_OLD)
w1_H_OLD = w1_H_OLD/r_w1_H_OLD
I_2 = np.identity(2)
U_2_OLD = np.outer(w1_H_OLD.T, w1_H_OLD)
Q_2s_OLD = I_2 - 2 * U_2_OLD
north = np.array([0, 0])
west = np.array([1, 0, 0])
Q_2m_OLD = np.insert(Q_2s_OLD, 0, north, axis=0)
Q_2_OLD = np.insert(Q_2m_OLD, 0, west, axis=1)
Q_OLD = Q_1_OLD @ Q_2_OLD
check_ortho_OLD = Q_OLD.T @ Q_OLD
L_2_OLD = A_OLD @ Q_OLD
#
df_coords_NEW = pd.read_csv(N, sep='\\s+',  header=None, names=["X","Y","Z"])
coords_NEW = df_coords_NEW.to_numpy()
origin_NEW = coords_NEW[X0-1]
coords_shift_NEW = coords_NEW - origin_NEW
angular_basis = [X1-1, X2-1, X3-1]
A_NEW = coords_shift_NEW[angular_basis]
v1_NEW = A_NEW[0]
r_v1_NEW = np.linalg.norm(v1_NEW)
v1_H_NEW = v1_NEW.copy()
v1_H_NEW[0] = v1_NEW[0]- r_v1_NEW
v1_H_NEW = v1_H_NEW/2
r_v1_H_NEW = np.linalg.norm(v1_H_NEW)
v1_H_NEW = v1_H_NEW/r_v1_H_NEW
I_3 = np.identity(3)
U_1_NEW = np.outer(v1_H_NEW.T, v1_H_NEW)
Q_1_NEW = I_3 - 2 * U_1_NEW
L_1_NEW = A_NEW @ Q_1_NEW
S_NEW = L_1_NEW[1:3, 1:3]
w1_NEW = S_NEW[0]
r_w1_NEW = np.linalg.norm(w1_NEW)
w1_H_NEW = w1_NEW.copy()
w1_H_NEW[0] = w1_NEW[0]- r_w1_NEW
w1_H_NEW = w1_H_NEW/2
r_w1_H_NEW = np.linalg.norm(w1_H_NEW)
w1_H_NEW = w1_H_NEW/r_w1_H_NEW
I_2 = np.identity(2)
U_2_NEW = np.outer(w1_H_NEW.T, w1_H_NEW)
Q_2s_NEW = I_2 - 2 * U_2_NEW
north = np.array([0, 0])
west = np.array([1, 0, 0])
Q_2m_NEW = np.insert(Q_2s_NEW, 0, north, axis=0)
Q_2_NEW = np.insert(Q_2m_NEW, 0, west, axis=1)
Q_NEW = Q_1_NEW @ Q_2_NEW
check_ortho_NEW = Q_NEW.T @ Q_NEW
L_2_NEW = A_NEW @ Q_NEW
#
DB = Q_NEW @ Q_OLD.T
DBed = coords_shift_NEW @ DB + origin_OLD
np.savetxt("%s.DBed" % (N), DBed, fmt='%.5f', delimiter=' ')
 
print("L_2_OLD", L_2_OLD)
print("L_2_NEW", L_2_NEW)   
