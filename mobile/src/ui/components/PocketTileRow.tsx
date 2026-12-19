import { useState } from "react";
import { Pressable, StyleSheet, Text, View } from "react-native";

import type { PocketTileOffer, Recorder } from "../../recording/Recorder";
import { colors, radius, spacing } from "../theme";

const BY_HAND =
  "Swipe down twice from the top of the screen, tap the pencil, and drag "
  + "\u201cRecord crows\u201d into your tiles.";

const ANSWERS: Record<PocketTileOffer, string> = {
  added:
    "Added. Swipe down twice from the top of the screen: Android puts it on the last "
    + "page. Tap the pencil there to drag it to the front.",
  alreadyAdded: "It is already in your quick settings.",
  declined: `Not added. To add it later: ${BY_HAND}`,
  failed: `Android did not show the prompt. ${BY_HAND}`,
  unsupported: BY_HAND,
};

/** Offers the Quick Settings tile that starts and stops a recording. */
export function PocketTileRow({ recorder }: { recorder: Recorder }) {
  const [answer, setAnswer] = useState<PocketTileOffer | undefined>();

  const offer = async () => {
    try {
      setAnswer(await recorder.offerPocketTile?.());
    } catch {
      setAnswer("failed");
    }
  };

  return (
    <View style={styles.row}>
      <View style={styles.text}>
        <Text style={styles.label}>Quick settings button</Text>
        <Text style={styles.hint}>
          {answer
            ? ANSWERS[answer]
            : "Record from the top of your phone. Tap once to start, which opens the app, "
              + "and again to stop and save. Recording continues with the screen off."}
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
  );
}

const styles = StyleSheet.create({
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
