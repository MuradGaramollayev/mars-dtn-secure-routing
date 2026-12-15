"""Link budget and contact windows (Section 3.2 of the paper).

Pr = Pt + (Dt + Dr) - (Lt + Lr + Lp + Li + PLt + PLr + SL)      [dBm]
Rb = 10 ** ((Pr - N0 - SNR) / 10)                               [bit/s]
"""

from dataclasses import dataclass

import numpy as np

BOLTZMANN_DBM = -198.6  # dBm per K per Hz
LIGHT_SPEED = 299_792_458.0
MARS_RADIUS_KM = 3389.5


@dataclass(frozen=True)
class LinkBudget:
    """A UHF surface-to-orbit link. Default values are illustrative."""

    transmit_dbm: float = 40.0  # 10 W
    transmit_gain_dbi: float = 3.0
    receive_gain_dbi: float = 3.0
    transmit_loss_db: float = 1.0
    receive_loss_db: float = 1.0
    polarisation_loss_db: float = 0.5
    interference_loss_db: float = 1.0
    transmit_pointing_db: float = 0.5
    receive_pointing_db: float = 0.5
    frequency_hz: float = 401.6e6
    noise_temperature_k: float = 600.0
    required_snr_db: float = 5.0  # BPSK, as in the paper

    def space_loss_db(self, range_km):
        """Free-space path loss."""
        metres = np.asarray(range_km, dtype=float) * 1e3
        return 20 * np.log10(4 * np.pi * metres * self.frequency_hz / LIGHT_SPEED)

    def received_dbm(self, range_km):
        """Received power Pr."""
        losses = (
            self.transmit_loss_db
            + self.receive_loss_db
            + self.polarisation_loss_db
            + self.interference_loss_db
            + self.transmit_pointing_db
            + self.receive_pointing_db
            + self.space_loss_db(range_km)
        )
        return self.transmit_dbm + self.transmit_gain_dbi + self.receive_gain_dbi - losses

    def data_rate_bps(self, range_km):
        """Zero-margin data rate Rb."""
        noise_density = BOLTZMANN_DBM + 10 * np.log10(self.noise_temperature_k)
        return 10 ** ((self.received_dbm(range_km) - noise_density - self.required_snr_db) / 10)


def slant_range_km(elevation_deg, altitude_km: float = 400.0):
    """Distance from a surface node to an orbiter at the given elevation."""
    sine = np.sin(np.radians(elevation_deg))
    orbit = MARS_RADIUS_KM + altitude_km
    return np.sqrt(orbit**2 - MARS_RADIUS_KM**2 * (1 - sine**2)) - MARS_RADIUS_KM * sine


def window_rates(rng: np.random.Generator, windows: int, link: LinkBudget | None = None):
    """Rb of each contact window, from a random peak elevation."""
    link = link or LinkBudget()
    return link.data_rate_bps(slant_range_km(rng.uniform(15.0, 90.0, windows)))
