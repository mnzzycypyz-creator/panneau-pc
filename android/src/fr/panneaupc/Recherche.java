package fr.panneaupc;

import java.io.InputStream;
import java.net.*;
import java.util.*;
import java.util.concurrent.*;

/** Trouve le PC sur le Wi-Fi : essaie chaque adresse du reseau, puis verifie que c'est bien le panneau. */
final class Recherche {
  static final int[] PORTS = {8765, 8766, 8767};

  static boolean estPanneau(String base) {
    HttpURLConnection c = null;
    try {
      c = (HttpURLConnection) new URL(base + "manifest.json").openConnection(Proxy.NO_PROXY);
      c.setConnectTimeout(1500); c.setReadTimeout(2500); c.setInstanceFollowRedirects(false);
      if (c.getResponseCode() != 200) return false;
      InputStream e = c.getInputStream(); byte[] b = new byte[4000]; int n = 0, k;
      while (n < b.length && (k = e.read(b, n, b.length - n)) > 0) n += k;
      return new String(b, 0, n, "UTF-8").contains("Panneau");
    } catch (Exception x) { return false; } finally { if (c != null) c.disconnect(); }
  }

  /** Adresses des autres appareils du meme reseau (au plus 254). */
  static List<String> voisins() {
    List<String> r = new ArrayList<>();
    try {
      for (NetworkInterface i : Collections.list(NetworkInterface.getNetworkInterfaces())) {
        if (!i.isUp() || i.isLoopback() || i.isPointToPoint()) continue;          // pas le reseau mobile ni un VPN
        for (InetAddress a : Collections.list(i.getInetAddresses())) {
          if (!(a instanceof Inet4Address) || !a.isSiteLocalAddress()) continue;
          String s = a.getHostAddress(), debut = s.substring(0, s.lastIndexOf('.') + 1);
          for (int n = 1; n < 255; n++) if (!s.equals(debut + n)) r.add(debut + n);
        }
      }
    } catch (SocketException x) { }
    return r;
  }

  static String chercher(List<String> adresses) {
    ExecutorService f = Executors.newFixedThreadPool(48);
    try {
      for (int port : PORTS) {
        CompletionService<String> s = new ExecutorCompletionService<>(f);
        final int p = port;
        for (final String a : adresses) s.submit(new Callable<String>() { public String call() {
          try (Socket k = new Socket(Proxy.NO_PROXY)) { k.connect(new InetSocketAddress(a, p), 700); } catch (Exception x) { return null; }
          String base = "http://" + a + ":" + p + "/"; return estPanneau(base) ? base : null; } });
        for (int i = 0; i < adresses.size(); i++) { String b = s.take().get(); if (b != null) return b; }
      }
    } catch (InterruptedException | ExecutionException x) { } finally { f.shutdownNow(); }
    return null;
  }

  /** "192.168.1.27", "192.168.1.27:8765" ou l'adresse complete -> "http://192.168.1.27:8765/" */
  static String nettoyer(String t) {
    t = t.trim().replaceFirst("(?i)^https?://", "").replaceFirst("/.*$", "").replace(" ", "");
    if (!t.matches("[A-Za-z0-9.-]+(:\\d{1,5})?")) return null;
    return "http://" + (t.contains(":") ? t : t + ":8765") + "/";
  }
}
