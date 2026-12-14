import i18n from "../../i18n";
import en from "./i18n.en.json";
import kn from "./i18n.kn.json";

// Shop strings ship in the shop chunk, so other screens (maker, kanban) stay within their size budget.
// Every shop screen imports this module first; adding the same bundle again is harmless.
i18n.addResourceBundle("en", "translation", { shop: en }, true, true);
i18n.addResourceBundle("kn", "translation", { shop: kn }, true, true);
