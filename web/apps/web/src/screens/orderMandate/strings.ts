import i18n from "../../i18n";
import en from "./i18n.en.json";
import kn from "./i18n.kn.json";

// Order-mandate strings ship in the order-mandate chunk, not in the entry bundle (see screens/shop/strings.ts).
i18n.addResourceBundle("en", "translation", { omandate: en }, true, true);
i18n.addResourceBundle("kn", "translation", { omandate: kn }, true, true);
