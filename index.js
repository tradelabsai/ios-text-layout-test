import { registerRootComponent } from "expo";
import { Text, View } from "react-native";
import { createElement as h } from "react";
registerRootComponent(() => h(View, { style: { flex: 1, justifyContent: "center", alignItems: "center", backgroundColor: "#000" } }, h(Text, { style: { color: "#fff" } }, "empty")));
