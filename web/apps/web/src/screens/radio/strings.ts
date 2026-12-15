import i18n from "../../i18n";
import en from "./i18n.en.json";
import kn from "./i18n.kn.json";

// Radio strings ship in the radio chunk, not in the entry bundle (see screens/orderMandate/strings.ts).
i18n.addResourceBundle("en", "translation", { radio: en }, true, true);
i18n.addResourceBundle("kn", "translation", { radio: kn }, true, true);
