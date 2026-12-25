package picky;

import com.fazecast.jSerialComm.SerialPort;

import javax.imageio.ImageIO;
import javax.swing.*;
import java.awt.*;
import java.awt.event.ActionEvent;
import java.awt.image.BufferedImage;
import java.io.ByteArrayOutputStream;
import java.io.File;
import java.io.IOException;
import java.nio.ByteBuffer;
import java.nio.ByteOrder;
import java.nio.charset.StandardCharsets;
import java.util.Arrays;
import java.util.zip.CRC32;

public final class PickyUploader {
    static final int GRID_WIDTH = 48;
    static final int GRID_HEIGHT = 64;
    static final int DISPLAY_WIDTH = 240;
    static final int DISPLAY_HEIGHT = 320;
    static final int BAUD_RATE = 115200;
    static final int HEADER_SIZE = 16;
    static final byte[] MAGIC = {'P', 'C', 'K', '1'};

    private final JFrame frame = new JFrame("Picky Photo Uploader");
    private final JLabel preview = new JLabel("Open a photo to preview", SwingConstants.CENTER);
    private final JLabel status = new JLabel("Connect the TPM408-2.8 over USB.");
    private final JComboBox<String> portList = new JComboBox<>();
    private final JButton sendButton = new JButton("Send to board");
    private BufferedImage pixelImage;

    private PickyUploader() {
        frame.setDefaultCloseOperation(WindowConstants.EXIT_ON_CLOSE);
        frame.setLayout(new BorderLayout(12, 12));

        JButton openButton = new JButton("Open photo");
        JButton refreshButton = new JButton("Refresh ports");
        openButton.addActionListener(this::openPhoto);
        refreshButton.addActionListener(event -> refreshPorts());
        sendButton.addActionListener(event -> sendImage());

        JPanel controls = new JPanel(new FlowLayout(FlowLayout.LEFT));
        controls.add(openButton);
        controls.add(new JLabel("Serial port:"));
        controls.add(portList);
        controls.add(refreshButton);
        controls.add(sendButton);
        frame.add(controls, BorderLayout.NORTH);

        preview.setPreferredSize(new Dimension(DISPLAY_WIDTH, DISPLAY_HEIGHT));
        preview.setOpaque(true);
        preview.setBackground(Color.BLACK);
        frame.add(preview, BorderLayout.CENTER);

        status.setBorder(BorderFactory.createEmptyBorder(0, 8, 8, 8));
        frame.add(status, BorderLayout.SOUTH);
        frame.pack();
        frame.setLocationRelativeTo(null);
        refreshPorts();
        frame.setVisible(true);
    }

    private void openPhoto(ActionEvent event) {
        JFileChooser chooser = new JFileChooser();
        if (chooser.showOpenDialog(frame) != JFileChooser.APPROVE_OPTION) {
            return;
        }
        try {
            BufferedImage input = ImageIO.read(chooser.getSelectedFile());
            if (input == null) {
                throw new IOException("The selected file is not a supported image.");
            }
            pixelImage = pixelate(input);
            preview.setIcon(new ImageIcon(scaleNearest(pixelImage, DISPLAY_WIDTH, DISPLAY_HEIGHT)));
            preview.setText("");
            status.setText("48×64 pixel preview, RGB565. Ready to send.");
        } catch (IOException | RuntimeException exception) {
            showError("Could not open photo", exception);
        }
    }

    private void refreshPorts() {
        String selected = (String) portList.getSelectedItem();
        portList.removeAllItems();
        for (SerialPort port : SerialPort.getCommPorts()) {
            portList.addItem(port.getSystemPortName());
        }
        if (selected != null) {
            portList.setSelectedItem(selected);
        }
        if (portList.getSelectedItem() == null && portList.getItemCount() > 0) {
            portList.setSelectedIndex(0);
        }
    }

    private void sendImage() {
        if (pixelImage == null) {
            JOptionPane.showMessageDialog(frame, "Open a photo before sending it.", "No photo", JOptionPane.WARNING_MESSAGE);
            return;
        }
        String portName = (String) portList.getSelectedItem();
        if (portName == null) {
            JOptionPane.showMessageDialog(frame, "No serial port found. Check the USB cable and refresh ports.", "No board", JOptionPane.WARNING_MESSAGE);
            return;
        }

        BufferedImage image = pixelImage;
        sendButton.setEnabled(false);
        status.setText("Connecting to " + portName + "…");
        new SwingWorker<Void, Void>() {
            @Override
            protected Void doInBackground() throws Exception {
                upload(portName, image);
                return null;
            }

            @Override
            protected void done() {
                sendButton.setEnabled(true);
                try {
                    get();
                    status.setText("Image saved and displayed on the board.");
                } catch (Exception exception) {
                    Throwable cause = exception.getCause() == null ? exception : exception.getCause();
                    status.setText("Upload failed.");
                    showError("Could not send image", cause);
                }
            }
        }.execute();
    }

    static BufferedImage pixelate(BufferedImage source) {
        double targetAspect = (double) GRID_WIDTH / GRID_HEIGHT;
        int cropWidth = source.getWidth();
        int cropHeight = source.getHeight();
        if ((double) cropWidth / cropHeight > targetAspect) {
            cropWidth = (int) Math.round(cropHeight * targetAspect);
        } else {
            cropHeight = (int) Math.round(cropWidth / targetAspect);
        }
        int left = (source.getWidth() - cropWidth) / 2;
        int top = (source.getHeight() - cropHeight) / 2;
        BufferedImage result = new BufferedImage(GRID_WIDTH, GRID_HEIGHT, BufferedImage.TYPE_INT_RGB);
        Graphics2D graphics = result.createGraphics();
        try {
            graphics.setRenderingHint(RenderingHints.KEY_INTERPOLATION, RenderingHints.VALUE_INTERPOLATION_BICUBIC);
            graphics.drawImage(source, 0, 0, GRID_WIDTH, GRID_HEIGHT,
                    left, top, left + cropWidth, top + cropHeight, null);
        } finally {
            graphics.dispose();
        }
        return result;
    }

    private static BufferedImage scaleNearest(BufferedImage source, int width, int height) {
        BufferedImage enlarged = new BufferedImage(width, height, BufferedImage.TYPE_INT_RGB);
        Graphics2D graphics = enlarged.createGraphics();
        try {
            graphics.setRenderingHint(RenderingHints.KEY_INTERPOLATION, RenderingHints.VALUE_INTERPOLATION_NEAREST_NEIGHBOR);
            graphics.drawImage(source, 0, 0, width, height, null);
        } finally {
            graphics.dispose();
        }
        return enlarged;
    }

    static byte[] createPacket(BufferedImage image) {
        if (image.getWidth() != GRID_WIDTH || image.getHeight() != GRID_HEIGHT) {
            throw new IllegalArgumentException("Expected a 48×64 image.");
        }
        ByteBuffer payload = ByteBuffer.allocate(GRID_WIDTH * GRID_HEIGHT * 2).order(ByteOrder.LITTLE_ENDIAN);
        for (int y = 0; y < GRID_HEIGHT; y++) {
            for (int x = 0; x < GRID_WIDTH; x++) {
                int rgb = image.getRGB(x, y);
                int r = (rgb >> 16) & 0xff;
                int g = (rgb >> 8) & 0xff;
                int b = rgb & 0xff;
                payload.putShort((short) (((r >> 3) << 11) | ((g >> 2) << 5) | (b >> 3)));
            }
        }
        byte[] pixels = payload.array();
        CRC32 crc = new CRC32();
        crc.update(pixels);
        ByteBuffer packet = ByteBuffer.allocate(HEADER_SIZE + pixels.length).order(ByteOrder.LITTLE_ENDIAN);
        packet.put(MAGIC);
        packet.putShort((short) GRID_WIDTH);
        packet.putShort((short) GRID_HEIGHT);
        packet.putInt(pixels.length);
        packet.putInt((int) crc.getValue());
        packet.put(pixels);
        return packet.array();
    }

    private static void upload(String portName, BufferedImage image) throws Exception {
        SerialPort port = SerialPort.getCommPort(portName);
        port.setComPortParameters(BAUD_RATE, 8, SerialPort.ONE_STOP_BIT, SerialPort.NO_PARITY);
        port.setComPortTimeouts(SerialPort.TIMEOUT_READ_SEMI_BLOCKING, 100, 0);
        if (!port.openPort()) {
            throw new IOException("Could not open " + portName + ". Close other serial monitor windows and try again.");
        }
        try {
            Thread.sleep(1800);
            port.flushIOBuffers();
            awaitReady(port);
            byte[] packet = createPacket(image);
            int written = port.writeBytes(packet, packet.length);
            if (written != packet.length) {
                throw new IOException("Serial write stopped after " + written + " of " + packet.length + " bytes.");
            }
            String response = readLine(port, 5000);
            if (!"OK".equals(response)) {
                throw new IOException(response == null || response.isEmpty()
                        ? "The board did not acknowledge the image."
                        : "Board rejected the image: " + response);
            }
        } finally {
            port.closePort();
        }
    }

    private static void awaitReady(SerialPort port) throws Exception {
        long deadline = System.currentTimeMillis() + 10000;
        while (System.currentTimeMillis() < deadline) {
            port.writeBytes(new byte[]{'?'}, 1);
            String response = readLine(port, 500);
            if ("READY".equals(response)) {
                return;
            }
        }
        throw new IOException("The board did not respond. Check that the firmware is flashed and the port is correct.");
    }

    private static String readLine(SerialPort port, long timeoutMillis) throws IOException {
        long deadline = System.currentTimeMillis() + timeoutMillis;
        ByteArrayOutputStream line = new ByteArrayOutputStream();
        byte[] oneByte = new byte[1];
        while (System.currentTimeMillis() < deadline) {
            int count = port.readBytes(oneByte, 1);
            if (count == 1) {
                if (oneByte[0] == '\n') {
                    return line.toString(StandardCharsets.US_ASCII).trim();
                }
                if (oneByte[0] != '\r' && line.size() < 256) {
                    line.write(oneByte[0]);
                }
            }
        }
        return line.size() == 0 ? null : line.toString(StandardCharsets.US_ASCII).trim();
    }

    private void showError(String title, Throwable exception) {
        JOptionPane.showMessageDialog(frame, exception.getMessage(), title, JOptionPane.ERROR_MESSAGE);
    }

    private static void selfTest() {
        BufferedImage source = new BufferedImage(200, 100, BufferedImage.TYPE_INT_RGB);
        Graphics2D graphics = source.createGraphics();
        graphics.setColor(Color.RED);
        graphics.fillRect(0, 0, source.getWidth(), source.getHeight());
        graphics.dispose();
        BufferedImage pixel = pixelate(source);
        if (pixel.getWidth() != GRID_WIDTH || pixel.getHeight() != GRID_HEIGHT) {
            throw new AssertionError("Photo conversion dimensions do not match the firmware grid.");
        }
        byte[] packet = createPacket(pixel);
        ByteBuffer header = ByteBuffer.wrap(packet).order(ByteOrder.LITTLE_ENDIAN);
        byte[] magic = new byte[4];
        header.get(magic);
        int width = Short.toUnsignedInt(header.getShort());
        int height = Short.toUnsignedInt(header.getShort());
        int length = header.getInt();
        long expectedCrc = Integer.toUnsignedLong(header.getInt());
        byte[] payload = Arrays.copyOfRange(packet, HEADER_SIZE, packet.length);
        CRC32 crc = new CRC32();
        crc.update(payload);
        if (!Arrays.equals(magic, MAGIC) || width != GRID_WIDTH || height != GRID_HEIGHT
                || length != GRID_WIDTH * GRID_HEIGHT * 2 || expectedCrc != crc.getValue()) {
            throw new AssertionError("Serial frame does not match the PCK1 wire format.");
        }
        if ((payload[0] & 0xff) != 0x00 || (payload[1] & 0xff) != 0xf8) {
            throw new AssertionError("RGB565 red pixel is not little-endian.");
        }
        System.out.println("Java editor self-test passed.");
    }

    public static void main(String[] args) {
        if (args.length == 1 && "--self-test".equals(args[0])) {
            selfTest();
            return;
        }
        SwingUtilities.invokeLater(PickyUploader::new);
    }
}
