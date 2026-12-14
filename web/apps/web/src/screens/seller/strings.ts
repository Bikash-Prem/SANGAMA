import i18n from "../../i18n";
import en from "./i18n.en.json";
import kn from "./i18n.kn.json";

// Seller strings ship in the seller chunk (see screens/shop/strings.ts for why).
i18n.addResourceBundle("en", "translation", { seller: en }, true, true);
i18n.addResourceBundle("kn", "translation", { seller: kn }, true, true);
