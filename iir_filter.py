class IIR1:
    """Direct Form I biquad. Assumes a0 = 1 (normalised, as in SOS from butter/bessel)."""
    def __init__(self, a1, a2, b0, b1, b2):
        self.a1 = a1
        self.a2 = a2
        self.b0 = b0
        self.b1 = b1
        self.b2 = b2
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
    """Direct Form II biquad. Assumes a0 = 1 (normalised, as in SOS from butter/bessel)."""
    def __init__(self, a1, a2, b0, b1, b2):
        self.a1 = a1
        self.a2 = a2
        self.b0 = b0
        self.b1 = b1
        self.b2 = b2
        self.w1 = 0
        self.w2 = 0

    def filter(self, value):
        input_acc = value
        input_acc = input_acc - (self.a1 * self.w1)
        input_acc = input_acc - (self.a2 * self.w2)

        output_acc = input_acc * self.b0
        output_acc = output_acc + (self.b1 * self.w1)
        output_acc = output_acc + (self.b2 * self.w2)

        self.w2 = self.w1
        self.w1 = input_acc

        return output_acc
        
class IIRChain:
    def __init__(self, sos):
        self.sections = [IIR2(coeffs) for coeffs in sos]

    def filter(self, iir):

        # get input coeffs 
        # create iir filter
        # run filter
        # put output into next and return


