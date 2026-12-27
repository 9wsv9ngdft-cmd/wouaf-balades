"""Écran sans écran : l'image reste en mémoire, miroir.h l'envoie au téléphone."""

import esphome.codegen as cg
from esphome.components import display
import esphome.config_validation as cv
from esphome.const import CONF_ID, PLATFORM_HOST

Toile = cg.esphome_ns.namespace("toile").class_("Toile", display.Display)

CONFIG_SCHEMA = cv.All(
    display.FULL_DISPLAY_SCHEMA.extend({cv.GenerateID(): cv.declare_id(Toile)}),
    cv.only_on(PLATFORM_HOST),
)


async def to_code(config):
    cg.add_build_flag("-lz")  # miroir.h compresse les images
    await display.register_display(cg.new_Pvariable(config[CONF_ID]), config)
