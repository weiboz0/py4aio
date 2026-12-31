"""Mistakes that students make in C7; read by `cases-check`, never run."""

MISTAKES = {
    "c7-try-python-inheritance": [
        ("only the constructor is written, and no method is overridden",
         ("super().__init__(base)\n        self.extra = extra\n\n    def price(self, km):\n"
          "        return super().price(km) + self.extra"),
         "super().__init__(base + extra)"),
        ("the night price forgets the extra", "return super().price(km) + self.extra", "return super().price(km)"),
        ("the extra replaces the ordinary price", "return super().price(km) + self.extra", "return self.extra"),
        ("the price per kilometre is lost", "return super().price(km) + self.extra", "return self.base + self.extra"),
        ("the extra is charged once, not for every ride", "night_cost = night.total(night_trips)",
         "night_cost = Fare(base_price).total(night_trips) + night_extra"),
        ("the total is asked for twice, so the rides count double", "night_rides = night.rides",
         "night.total(night_trips); night_rides = night.rides"),
        ("the rides are read before the total", "night_cost = night.total(night_trips)\nnight_rides = night.rides",
         "night_rides = night.rides\nnight_cost = night.total(night_trips)"),
        ("a new object has no rides yet", "night_rides = night.rides",
         "night_rides = NightFare(base_price, night_extra).rides"),
    ],
}
