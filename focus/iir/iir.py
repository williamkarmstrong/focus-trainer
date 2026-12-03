class IIR1:
    """
    Direct Form I biquad. 
    Assumes a0 = 1 (normalised, as in SOS from butter/bessel).
    """
    def __init__(self, b0, b1, b2, a1, a2):
        self.b0 = b0
        self.b1 = b1
        self.b2 = b2
        self.a1 = a1
        self.a2 = a2
        self.x1 = 0
        self.x2 = 0
        self.y1 = 0
        self.y2 = 0

    def filter(self, value):
        out = value * self.b0
        out = out + (self.b1 * self.x1)
        out = out + (self.b2 * self.x2)
        out = out - (self.a1 * self.y1)
        out = out - (self.a2 * self.y2)

        self.x2 = self.x1
        self.x1 = value
        self.y2 = self.y1
        self.y1 = out

        return out

class IIR2:
    """
    Direct Form II biquad. 
    Assumes a0 = 1 (normalised, as in SOS from butter/bessel).
    """
    def __init__(self, b0, b1, b2, a1, a2):
        self.b0 = b0
        self.b1 = b1
        self.b2 = b2
        self.a1 = a1
        self.a2 = a2
        self.w1 = 0
        self.w2 = 0

    def filter(self, value):
        in_acc = value
        in_acc = in_acc - (self.a1 * self.w1)
        in_acc = in_acc - (self.a2 * self.w2)

        out_acc = in_acc * self.b0
        out_acc = out_acc + (self.b1 * self.w1)
        out_acc = out_acc + (self.b2 * self.w2)

        self.w2 = self.w1
        self.w1 = in_acc

        return out_acc

class OptimisedIIR2:
    __slots__ = ("b0", "b1", "b2", "a1", "a2", "w1", "w2")

    def __init__(self, b0, b1, b2, a1, a2):
        self.b0 = float(b0)
        self.b1 = float(b1)
        self.b2 = float(b2)
        self.a1 = float(a1)
        self.a2 = float(a2)
        self.w1 = 0
        self.w2 = 0

    def filter(self, value):
        w1, w2 = self.w1, self.w2
        in_acc = value - (self.a1 * w1)
        in_acc = in_acc - (self.a2 * w2)
        
        out_acc = in_acc * self.b0
        out_acc = out_acc + (self.b1 * w1)
        out_acc = out_acc + (self.b2 * w2)
        
        self.w2 = w1
        self.w1 = in_acc
        
        return out_acc
        
class IIRChain:
    def __init__(self, sos, cls=OptimisedIIR2):
        # SOS Row: [b0, b1, b2, a0, a1, a2]
        self.sections = [cls(row[0], row[1], row[2], row[4], row[5]) for row in sos]

    def filter(self, sample):
        for biquad in self.sections:
            sample = biquad.filter(sample)
        return sample
