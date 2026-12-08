"""Local finite differences on admitted endpoints, not global sensitivity."""
from math import isfinite

def derivative(x,h,lo,hi,values,unit_x,unit_y):
    if not all(type(v) in (int,float) and isfinite(v) for v in (x,h,lo,hi)) or h<=0 or not lo<=x<=hi or x+h==x or x-h==x:
        raise ValueError("invalid or unrepresentable step")
    if unit_x=="unknown" or unit_y=="unknown": raise ValueError("unknown derivative units")
    def slope(step):
        if lo<=x-step and x+step<=hi:
            a,b=x-step,x+step;method="central"
        elif x+step<=hi:
            a,b=x,x+step;method="forward"
        elif lo<=x-step:
            a,b=x-step,x;method="backward"
        else: raise ValueError("no admitted finite-difference endpoints")
        if a==b or a not in values or b not in values or values[a] is None or values[b] is None:
            raise ValueError("missing or failed endpoint")
        v=(values[b]-values[a])/(b-a)
        if not isfinite(v): raise ArithmeticError("numerical_failure")
        return v,method
    estimate,method=slope(h)
    try: half,half_method=slope(h/2)
    except ValueError: half=None;half_method=None
    return {"derivative":estimate,"method":method,"step":h,"unit":f"{unit_y}/{unit_x}","half_step_derivative":half,"half_step_method":half_method,"step_difference":None if half is None else abs(half-estimate)}
