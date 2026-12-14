import i18n from "../../i18n";
import en from "./i18n.en.json";
import kn from "./i18n.kn.json";

// Mandate strings ship in the mandate chunk (see screens/shop/strings.ts for why).
i18n.addResourceBundle("en", "translation", { mandate: en }, true, true);
i18n.addResourceBundle("kn", "translation", { mandate: kn }, true, true);
