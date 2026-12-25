import java.io.*;
import java.nio.charset.StandardCharsets;
import java.nio.file.*;
import java.security.*;
import java.security.cert.X509Certificate;
import java.util.Arrays;
import java.util.HexFormat;

// JDK 17 single-file program. No keystore passwords in arguments, logs or environment.
class PublisherRecovery {
    private static final String ALIAS = "dishnest-release";
    private static final String CERT = "c2c7dcb307420a1605c48a06a50d0893af1f606c2db45a95669735f2834e1012";

    private static KeyStore.PrivateKeyEntry prove(KeyStore store, char[] password) throws Exception {
        if (store.size() != 1 || !store.isKeyEntry(ALIAS)) throw new KeyStoreException();
        var protection = new KeyStore.PasswordProtection(password);
        KeyStore.PrivateKeyEntry key;
        try {
            key = (KeyStore.PrivateKeyEntry) store.getEntry(ALIAS, protection);
        } finally {
            protection.destroy();
        }
        var certificate = (X509Certificate) key.getCertificate();
        var digest = MessageDigest.getInstance("SHA-256").digest(certificate.getEncoded());
        if (!CERT.equals(HexFormat.of().formatHex(digest))) throw new KeyStoreException();
        certificate.checkValidity();
        var challenge = new byte[64];
        new SecureRandom().nextBytes(challenge);
        var signature = Signature.getInstance("SHA256withRSA");
        signature.initSign(key.getPrivateKey());
        signature.update(challenge);
        byte[] proof = signature.sign();
        signature.initVerify(certificate);
        signature.update(challenge);
        if (!signature.verify(proof)) throw new SignatureException();
        return key;
    }

    private static void run(String[] args) throws Exception {
        boolean export = args.length == 3 && args[0].equals("export");
        if (!export && !(args.length == 2 && args[0].equals("verify"))) throw new IllegalArgumentException();
        var input = new BufferedReader(new InputStreamReader(System.in, StandardCharsets.US_ASCII));
        char[] source = input.readLine().toCharArray();
        char[] destination = null;
        try {
            var store = KeyStore.getInstance(export ? "JKS" : "PKCS12");
            try (var file = Files.newInputStream(Path.of(args[1]))) { store.load(file, source); }
            var entry = prove(store, source);
            if (export) {
                destination = input.readLine().toCharArray();
                if (destination.length < 20 || Arrays.equals(source, destination)) throw new IllegalArgumentException();
                for (char c : destination) if (c < 32 || c > 126) throw new IllegalArgumentException();
                Security.setProperty("keystore.pkcs12.keyProtectionAlgorithm", "PBEWithHmacSHA256AndAES_256");
                Security.setProperty("keystore.pkcs12.certProtectionAlgorithm", "PBEWithHmacSHA256AndAES_256");
                Security.setProperty("keystore.pkcs12.macAlgorithm", "HmacPBESHA256");
                for (var prop : new String[]{"keyPbeIterationCount", "certPbeIterationCount", "macIterationCount"})
                    Security.setProperty("keystore.pkcs12." + prop, "600000");
                var backup = KeyStore.getInstance("PKCS12");
                backup.load(null, destination);
                backup.setKeyEntry(ALIAS, entry.getPrivateKey(), destination, entry.getCertificateChain());
                var bytes = new ByteArrayOutputStream();
                backup.store(bytes, destination);
                var check = KeyStore.getInstance("PKCS12");
                check.load(new ByteArrayInputStream(bytes.toByteArray()), destination);
                prove(check, destination);
                Files.write(Path.of(args[2]), bytes.toByteArray(), StandardOpenOption.CREATE_NEW);
            }
        } finally {
            Arrays.fill(source, '\0');
            if (destination != null) Arrays.fill(destination, '\0');
        }
    }

    public static void main(String[] args) {
        try {
            run(args);
            System.out.println("VERIFIED " + CERT);
        } catch (Exception e) {
            System.err.println("Recovery operation failed: " + e.getClass().getSimpleName());
            System.exit(1);
        }
    }
}
