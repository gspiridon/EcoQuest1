
from abc import ABC, abstractmethod


# ==========================================
# RECYCLING SESSION CLASS
# ==========================================

class RecyclingSession:

    XP_PER_PACKAGE = 10

    DEPOSIT_PER_PACKAGE = 0.50

    MAX_PACKAGES = 1000


    def __init__(self, plastic, glass, metal):

        quantities = [plastic, glass, metal]

        for quantity in quantities:

            if type(quantity) is not int:

                raise ValueError(
                    "Quantities must be integers."
                )

            if quantity < 0:

                raise ValueError(
                    "Quantities cannot be negative."
                )

        total = sum(quantities)

        if not 1 <= total <= self.MAX_PACKAGES:

            raise ValueError(
                "Please enter between 1 and 1000 packages."
            )

        self.__plastic = plastic

        self.__glass = glass

        self.__metal = metal


    @property
    def plastic(self):

        return self.__plastic


    @property
    def glass(self):

        return self.__glass


    @property
    def metal(self):

        return self.__metal


    @property
    def total_packages(self):

        return (
            self.__plastic
            + self.__glass
            + self.__metal
        )


    def calculate_xp(self):

        return (
            self.total_packages
            * self.XP_PER_PACKAGE
        )


    def calculate_deposit(self):

        return round(
            self.total_packages
            * self.DEPOSIT_PER_PACKAGE,
            2
        )


    def to_dict(self):

        return {

            "plastic": self.plastic,

            "glass": self.glass,

            "metal": self.metal,

            "total_packages": self.total_packages,

            "xp_earned": self.calculate_xp(),

            "recovered_deposit": self.calculate_deposit()
        }


# ==========================================
# ABSTRACT RECYCLING POINT CLASS
# ==========================================

class RecyclingPoint(ABC):

    def __init__(self, data):

        self._data = dict(data)


    @property
    def name(self):

        return self._data.get(
            "name", "SGR Return Point"
        )


    @property
    def address(self):

        return self._data.get(
            "address", ""
        )


    @abstractmethod
    def get_return_label(self):

        pass


    def to_dict(self):

        data = self._data.copy()

        data["return_label"] = (
            self.get_return_label()
        )

        return data


# ==========================================
# AUTOMATIC RECYCLING POINT
# ==========================================

class AutomaticPoint(RecyclingPoint):

    def get_return_label(self):

        return "Automatic (RVM)"


# ==========================================
# MANUAL RECYCLING POINT
# ==========================================

class ManualPoint(RecyclingPoint):

    def get_return_label(self):

        return "Manual Return"


# ==========================================
# UNKNOWN RECYCLING POINT
# ==========================================

class UnknownPoint(RecyclingPoint):

    def get_return_label(self):

        return "Unconfirmed Type"


# ==========================================
# RECYCLING POINT FACTORY
# ==========================================

def create_recycling_point(data):

    return_type = str(
        data.get("return_type") or "UNKNOWN"
    ).strip().upper()

    if return_type == "RVM":

        return AutomaticPoint(data)

    elif return_type == "MANUAL":

        return ManualPoint(data)

    else:

        return UnknownPoint(data)
