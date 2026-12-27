"""Trajetória periódica com amostragem por comprimento de arco."""
from math import tau
import numpy as np


class Rota:
    def __init__(self):
        angle=np.linspace(0,tau,6001)
        x=280*np.sin(angle)+24*np.sin(3*angle+.16)
        y=-226*np.cos(angle+.15)+51*np.sin(2*angle+.55)
        z=107*np.cos(angle+.75)+29*np.sin(2*angle+.29)
        orbit=np.c_[x,y,z]
        self.distance=np.r_[0,np.cumsum(np.linalg.norm(np.diff(orbit,axis=0),axis=1))]
        self.length=self.distance[-1]
        self.orbit=orbit

    def pontos(self,dist):
        delta=dist%self.length
        return np.column_stack([
            np.interp(delta,self.distance,axis)
            for axis in self.orbit.T
        ])
