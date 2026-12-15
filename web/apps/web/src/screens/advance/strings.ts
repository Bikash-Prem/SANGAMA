import i18n from "../../i18n";
import en from "./i18n.en.json";
import kn from "./i18n.kn.json";

// Advance-payment strings ship in their own chunk, not in the entry bundle (see screens/orderMandate/strings.ts).
i18n.addResourceBundle("en", "translation", { advance: en }, true, true);
i18n.addResourceBundle("kn", "translation", { advance: kn }, true, true);
