"""A build whose pieces match a guide, shared by the Gherkin steps and the unit tests."""

DISC = "Disc"

# One relayed piece per slot of a build: 2 weapons and the 6 armor slots, with lines that
# respect every piece limit.
MATCHING_BUILD_LINES = {
    "Fan": ("Max Phys", "Power", "Crit", "Agility", "Momentum"),
    "Umbrella": ("Max Phys", "Power", "Crit", "Agility", "Momentum"),
    "Disc": ("Max Phys", "Power", "Crit", "Agility", "Min Phys"),
    "Pendant": ("Max Phys", "Power", "Crit", "Agility", "Momentum"),
    "Helm": ("Crit", "Max Phys", "Power", "Agility", "Momentum"),
    "Chest": ("Crit", "Max Phys", "Power", "Agility", "Momentum"),
    "Greaves": ("Max Phys", "Power", "Crit", "Agility", "Momentum"),
    "Bracer": ("Max Phys", "Power", "Crit", "Agility", "Momentum"),
}
