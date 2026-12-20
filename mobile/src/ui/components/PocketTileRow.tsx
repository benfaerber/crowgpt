import { useState } from "react";
import { Pressable, StyleSheet, Text, View } from "react-native";

import type { QuickTileAction } from "../../domain/settings";
import type { PocketTileOffer, Recorder } from "../../recording/Recorder";
import { colors, radius, spacing } from "../theme";

const BY_HAND =
  "Swipe down twice from the top of the screen, tap the pencil, and drag "
  + "the CrowGPT tile into your tiles.";

const ANSWERS: Record<PocketTileOffer, string> = {
  added:
    "Added. Swipe down twice from the top of the screen: Android puts it on the last "
    + "page. Tap the pencil there to drag it to the front.",
  alreadyAdded: "It is already in your quick settings.",
  declined: `Not added. To add it later: ${BY_HAND}`,
  failed: `Android did not show the prompt. ${BY_HAND}`,
  unsupported: BY_HAND,
};

const ACTIONS: { key: QuickTileAction; label: string; detail: string }[] = [
  {
    key: "record",
    label: "Record",
    detail: "Tap once to start, which opens the app, and again to stop and save. "
      + "Recording continues with the screen off.",
  },
  {
    key: "pocket",
    label: "Screen-off listening",
    detail: "Tap to turn \u201c\u2026even with the screen off\u201d on, which opens the app, "
      + "and again to turn it off. Record still saves the last few seconds.",
  },
];

/** Offers the Quick Settings tile, and chooses what a tap on it does. */
export function PocketTileRow({
  recorder,
  action,
  onAction,
}: {
  recorder: Recorder;
  action: QuickTileAction;
  onAction: (action: QuickTileAction) => void;
}) {
  const [answer, setAnswer] = useState<PocketTileOffer | undefined>();

  const offer = async () => {
    try {
      setAnswer(await recorder.offerPocketTile?.());
    } catch {
      setAnswer("failed");
    }
  };

  const chosen = ACTIONS.find((option) => option.key === action) ?? ACTIONS[0];

  return (
    <View style={styles.group}>
      <View style={styles.row}>
        <View style={styles.text}>
          <Text style={styles.label}>Quick settings button</Text>
          <Text style={styles.hint}>
            {answer ? ANSWERS[answer] : "A button in the panel you swipe down from the top of the screen."}
          </Text>
        </View>
        <Pressable
          onPress={() => void offer()}
          accessibilityRole="button"
          style={({ pressed }) => [styles.button, pressed && styles.pressed]}
        >
          <Text style={styles.buttonText}>Add</Text>
        </Pressable>
      </View>
      <View style={styles.choices}>
        {ACTIONS.map((option) => {
          const on = option.key === chosen.key;
          return (
            <Pressable
              key={option.key}
              onPress={() => onAction(option.key)}
              accessibilityRole="radio"
              accessibilityState={{ selected: on }}
              style={({ pressed }) => [styles.choice, on && styles.choiceOn, pressed && styles.pressed]}
            >
              <Text style={[styles.choiceText, on && styles.choiceTextOn]}>{option.label}</Text>
            </Pressable>
          );
        })}
      </View>
      <Text style={styles.hint}>{chosen.detail}</Text>
    </View>
  );
}

const styles = StyleSheet.create({
  group: { gap: spacing.sm },
  choices: { flexDirection: "row", gap: spacing.sm },
  choice: {
    flex: 1,
    alignItems: "center",
    borderWidth: 1,
    borderColor: colors.border,
    borderRadius: radius.sm,
    paddingVertical: spacing.sm,
  },
  choiceOn: { borderColor: colors.accent, backgroundColor: colors.selectedRow },
  choiceText: { color: colors.textFaint, fontSize: 13, fontWeight: "600" },
  choiceTextOn: { color: colors.text },
  row: { flexDirection: "row", alignItems: "center", gap: spacing.md },
  text: { flex: 1, gap: 2 },
  label: { color: colors.text, fontSize: 14, fontWeight: "600" },
  hint: { color: colors.textFaint, fontSize: 12 },
  button: {
    backgroundColor: colors.accent,
    borderRadius: radius.sm,
    paddingHorizontal: spacing.lg,
    paddingVertical: spacing.sm,
  },
  buttonText: { color: "#fff", fontSize: 14, fontWeight: "700" },
  pressed: { opacity: 0.6 },
});
