import i18n from "../../i18n";
import en from "./i18n.en.json";
import kn from "./i18n.kn.json";

// Review strings ship with the screens that show reviews (shop, seller, coordinator), not in the entry bundle.
i18n.addResourceBundle("en", "translation", { reviews: en }, true, true);
i18n.addResourceBundle("kn", "translation", { reviews: kn }, true, true);
