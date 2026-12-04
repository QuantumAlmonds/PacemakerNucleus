import pickle as pkl
import numpy as np
import matplotlib
import matplotlib.pyplot as plt
from matplotlib import cm
from mpl_toolkits.mplot3d import Axes3D

matplotlib.use('Agg')

if __name__ == '__main__':

    elev = 15
    azim = -65
    with open("results_pacemaker_variation.pkl", 'rb') as f:
        results_dict = pkl.load(f)
        fig = plt.figure()
        cmap = cm.get_cmap('cool')
        norm = cm.colors.Normalize(vmin=70, vmax=104)
        ax = fig.add_subplot(111, projection='3d')
        for key in results_dict.keys():
            (ek, n_paces, n_rlys, n_p_p, n_p_r) = key
            freq, amp = results_dict[key]
            # Only care about EK, Freq, n_paces
            ax.scatter(ek, n_paces, freq, c=[cmap(n_paces/87)], alpha='0.5')
        ax.view_init(elev=elev, azim=azim)
        ax.set_xlabel(r'$E_K$', fontsize='large')
        ax.set_ylabel('Pacemaker cell count', fontsize='large')
        ax.set_zlabel('Frequency (Hz)', fontsize='large')
        plt.yticks(np.array([70, 78, 87, 96, 104]))
        fig.savefig('pacemaker_cell_variance.pdf', format='pdf')


    with open("results_relay_variation.pkl", 'rb') as f:
        results_dict = pkl.load(f)
        fig = plt.figure()
        cmap = cm.get_cmap('cool')
        norm = cm.colors.Normalize(vmin=16, vmax=24)
        ax = fig.add_subplot(111, projection='3d')
        for key in results_dict.keys():
            (ek, n_paces, n_rlys, n_p_p, n_p_r) = key
            freq, amp = results_dict[key]
            # Only care about EK, Freq, n_relays
            ax.scatter(ek, n_rlys, freq, c=[cmap(n_rlys/20)], alpha='0.5')
        ax.view_init(elev=elev, azim=azim)
        ax.set_xlabel(r'$E_K$', fontsize='large')
        ax.set_ylabel('Relay cell count', fontsize='large')
        ax.set_zlabel('Frequency (Hz)', fontsize='large')
        plt.yticks(np.array([16, 18, 20, 22, 24]))
        fig.savefig('relay_cell_variance.pdf', format='pdf')

    with open("results_p_p_variation.pkl", 'rb') as f:
        results_dict = pkl.load(f)
        fig = plt.figure()
        cmap = cm.get_cmap('cool')
        norm = cm.colors.Normalize(vmin=4, vmax=8)
        ax = fig.add_subplot(111, projection='3d')
        for key in results_dict.keys():
            (ek, n_paces, n_rlys, n_p_p, n_p_r) = key
            freq, amp = results_dict[key]
            # Only care about EK, Freq, p_p
            ax.scatter(ek, n_p_p, freq, c=[cmap(n_p_p/6)], alpha='0.5')
        ax.view_init(elev=elev, azim=azim)
        ax.set_xlabel(r'$E_K$', fontsize='large')
        ax.set_ylabel('P->P projections (per pacemaker cell)', fontsize='large')
        ax.set_zlabel('Frequency (Hz)', fontsize='large')
        plt.yticks(np.array([4, 5, 6, 7, 8]))
        fig.savefig('n_p_p_variance.pdf', format='pdf')

    with open("results_p_r_variation.pkl", 'rb') as f:
        results_dict = pkl.load(f)
        fig = plt.figure()
        cmap = cm.get_cmap('cool')
        norm = cm.colors.Normalize(vmin=5, vmax=9)
        ax = fig.add_subplot(111, projection='3d')
        for key in results_dict.keys():
            (ek, n_paces, n_rlys, n_p_p, n_p_r) = key
            freq, amp = results_dict[key]
            # Only care about EK, Freq, p_r
            ax.scatter(ek, n_p_r, freq, c=[cmap(n_p_r/7)], alpha='0.5')
        ax.view_init(elev=elev, azim=azim)
        ax.set_xlabel(r'$E_K$', fontsize='large')
        ax.set_ylabel('P->R projections (per pacemaker cell)', fontsize='large')
        ax.set_zlabel('Frequency (Hz)', fontsize='large')
        plt.yticks(np.array([5, 6, 7, 8, 9]))
        fig.savefig('n_p_r_variance.pdf', format='pdf')