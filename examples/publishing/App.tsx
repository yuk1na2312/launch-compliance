import { GoogleSignin } from "@react-native-google-signin/google-signin";
import { Button, Linking, View } from "react-native";

export default function App() {
  return (
    <View>
      <Button title="Sign in with Google" onPress={() => GoogleSignin.signIn()} />
      <Button title="Create account" onPress={() => Linking.openURL("https://example.invalid/signup")} />
      <Button title="Delete account" onPress={() => Linking.openURL("mailto:help@example.invalid")} />
    </View>
  );
}
