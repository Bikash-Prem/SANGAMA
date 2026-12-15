import i18n from "../../i18n";
import en from "./i18n.en.json";
import kn from "./i18n.kn.json";

// Sell-on-SANGAMA strings ship in their own chunk (see screens/shop/strings.ts for why).
i18n.addResourceBundle("en", "translation", { sell: en }, true, true);
i18n.addResourceBundle("kn", "translation", { sell: kn }, true, true);
