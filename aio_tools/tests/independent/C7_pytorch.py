"""Independent solutions of C7-pytorch's Try-its, written from the page's text alone."""

SOLUTIONS = {
    "c7-try-python-inheritance": [("opus", '''\
class NightFare(Fare):
    def __init__(self, base, extra):
        super().__init__(base)
        self.extra = extra
    def price(self, km):
        return super().price(km) + self.extra
nf = NightFare(base_price, night_extra)
night_cost = nf.total(night_trips)
night_rides = nf.rides
''')],
}
