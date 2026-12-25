import com.dishnest.app.domain.VoiceCommand;
import com.dishnest.app.domain.VoiceParser;
import java.io.BufferedReader;
import java.io.InputStreamReader;
import java.nio.charset.StandardCharsets;

// Use the production Kotlin implementation, including its locale and number handling.
class CheckVoiceExamples {
    public static void main(String[] args) throws Exception {
        var input = new BufferedReader(new InputStreamReader(System.in, StandardCharsets.UTF_8));
        int count = 0;
        for (String line; (line = input.readLine()) != null; ) {
            String[] example = line.split("\t", -1);
            VoiceCommand command = VoiceParser.INSTANCE.parse(example[2], example[0]);
            String action = command.getClass().getSimpleName();
            if (!example[1].equals(action) ||
                    (command instanceof VoiceCommand.Timer timer && timer.getSeconds() != 300)) {
                throw new AssertionError(example[0] + " expected " + example[1] + " but got " + command);
            }
            count++;
        }
        System.out.println(count);
    }
}
