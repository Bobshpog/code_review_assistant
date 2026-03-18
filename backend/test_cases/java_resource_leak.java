public class FileProcessor {
    public java.util.List<String> readFile(String path) throws Exception {
        java.io.FileInputStream fis = new java.io.FileInputStream(path);
        java.io.BufferedReader reader = new java.io.BufferedReader(new java.io.InputStreamReader(fis));
        java.util.List<String> lines = new java.util.ArrayList<>();
        String line;
        while ((line = reader.readLine()) != null) {
            lines.add(line);
        }
        return lines;
    }
}
