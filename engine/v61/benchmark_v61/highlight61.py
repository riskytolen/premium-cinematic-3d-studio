"""Reusable deterministic material highlight, keyed to actual narration timestamps.
Works on vtkActor and vtkAssembly; does not move or duplicate geometry.
"""
from dataclasses import dataclass
import math
import numpy as np
import vtk

def leaves(prop):
    if isinstance(prop, vtk.vtkAssembly):
        parts=prop.GetParts();parts.InitTraversal()
        for _ in range(parts.GetNumberOfItems()):
            yield from leaves(parts.GetNextProp3D())
    elif isinstance(prop,vtk.vtkActor):yield prop

def smooth(x):
    x=max(0.,min(1.,float(x)));return x*x*(3-2*x)
@dataclass(frozen=True)
class Cue:
    target:str; start:float; end:float; label:str; color:tuple=(.035,.86,1.)
    def weight(self,t):
        # Short pre-roll, a readable hold, and smooth release; no flashing.
        return smooth((t-self.start+.14)/.24)*smooth((self.end+.48-t)/.32)
class HighlightDirector:
    def __init__(self,registry,cues):
        self.registry={k:[a for p in ps for a in leaves(p)] for k,ps in registry.items()};self.cues=sorted(cues,key=lambda c:c.start)
        assert all(c.target in self.registry and self.registry[c.target] and c.end>c.start>=0 for c in cues)
        self.original={a:tuple(a.GetProperty().GetColor()) for ps in self.registry.values() for a in ps}
        self.current={};self.enabled=True
    def state(self,t,enabled=True):
        # Winner-takes-most prevents conflicting colors if a word overlaps a parent cue.
        desired={};active={}
        if enabled:
            for c in self.cues:
                w=c.weight(t)
                if w<=0:continue
                active[c.target]=w
                for a in self.registry[c.target]:
                    if a not in desired or w>=desired[a][0]:desired[a]=(w,c.color)
        for a,base in self.original.items():
            w,c=desired.get(a,(0.,base));col=tuple((1-.78*w)*np.array(base)+.78*w*np.array(c))
            if self.current.get(a)!=col:a.GetProperty().SetColor(*col);self.current[a]=col
        return active
