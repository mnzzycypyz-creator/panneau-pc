package fr.panneaupc;

import android.app.Activity;
import android.content.*;
import android.graphics.Color;
import android.net.Uri;
import android.os.*;
import android.text.InputType;
import android.view.*;
import android.webkit.*;
import android.widget.*;

/** Affiche le panneau du PC en plein ecran ; le cherche tout seul sur le Wi-Fi s'il n'est pas connu ou a change d'adresse. */
public class Ecran extends Activity {
  private WebView page; private LinearLayout accueil; private TextView titre, aide; private ProgressBar rond; private Button bouton; private EditText champ;
  private String base; private boolean rate, encours; private int essai;

  @Override protected void onCreate(Bundle b) {
    super.onCreate(b);
    getWindow().addFlags(WindowManager.LayoutParams.FLAG_KEEP_SCREEN_ON);          // un panneau de controle reste allume
    FrameLayout fond = new FrameLayout(this); page = new WebView(this); page.setBackgroundColor(Color.rgb(23, 26, 36)); page.setVisibility(View.GONE);
    WebSettings r = page.getSettings(); r.setJavaScriptEnabled(true); r.setDomStorageEnabled(true); r.setAllowFileAccess(false); r.setAllowContentAccess(false);
    page.setOverScrollMode(View.OVER_SCROLL_NEVER);
    page.setWebViewClient(new WebViewClient() {
      @SuppressWarnings("deprecation") @Override public boolean shouldOverrideUrlLoading(WebView v, String lien) {     // cette forme existe sur toutes les versions
        Uri u = Uri.parse(lien); if (base != null && u.toString().startsWith(base)) return false;
        if ("https".equals(u.getScheme())) try { startActivity(new Intent(Intent.ACTION_VIEW, u)); } catch (ActivityNotFoundException x) { }
        return true; }
      @Override public void onReceivedError(WebView v, WebResourceRequest q, WebResourceError e) { if (q.isForMainFrame()) { rate = true; chercher(); } }
      @Override public void onPageFinished(WebView v, String u) { if (!rate && base != null && u.startsWith(base)) { accueil.setVisibility(View.GONE); page.setVisibility(View.VISIBLE); page.requestFocus(); } }
    });
    fond.addView(page); fond.addView(accueil()); setContentView(fond);
    base = garde().getString("base", null); if (base != null) ouvrir(base); else chercher();
  }

  private SharedPreferences garde() { return getSharedPreferences("panneau", MODE_PRIVATE); }
  private int px(int n) { return Math.round(n * getResources().getDisplayMetrics().density); }
  private TextView texte(int taille, int couleur) { TextView t = new TextView(this); t.setTextSize(taille); t.setTextColor(couleur); t.setGravity(Gravity.CENTER); return t; }
  private void poser(View v, int haut) { LinearLayout.LayoutParams p = new LinearLayout.LayoutParams(v instanceof ProgressBar ? ViewGroup.LayoutParams.WRAP_CONTENT : ViewGroup.LayoutParams.MATCH_PARENT, ViewGroup.LayoutParams.WRAP_CONTENT); p.topMargin = px(haut); accueil.addView(v, p); }

  private View accueil() {
    accueil = new LinearLayout(this); accueil.setOrientation(LinearLayout.VERTICAL); accueil.setGravity(Gravity.CENTER); accueil.setPadding(px(28), px(28), px(28), px(28));
    titre = texte(24, Color.rgb(238, 240, 246)); aide = texte(16, Color.rgb(164, 171, 192)); rond = new ProgressBar(this);
    bouton = new Button(this); bouton.setText("Chercher à nouveau"); bouton.setAllCaps(false); bouton.setOnClickListener(new View.OnClickListener() { public void onClick(View v) { chercher(); } });
    champ = new EditText(this); champ.setHint("Ou tape l'adresse affichée sur le PC"); champ.setSingleLine(true); champ.setGravity(Gravity.CENTER); champ.setTextColor(Color.WHITE); champ.setHintTextColor(Color.rgb(164, 171, 192));
    champ.setInputType(InputType.TYPE_CLASS_TEXT | InputType.TYPE_TEXT_VARIATION_URI); champ.setImeOptions(android.view.inputmethod.EditorInfo.IME_ACTION_GO);
    champ.setOnEditorActionListener(new TextView.OnEditorActionListener() { public boolean onEditorAction(TextView v, int a, KeyEvent e) {
      String s = Recherche.nettoyer(v.getText().toString()); if (s == null) v.setError("Adresse illisible"); else ouvrir(s); return true; } });
    poser(titre, 0); poser(aide, 12); poser(rond, 28); poser(bouton, 28); poser(champ, 16); return accueil;
  }

  private void dire(String t, String a, boolean cherche) { titre.setText(t); aide.setText(a); rond.setVisibility(cherche ? View.VISIBLE : View.GONE); bouton.setVisibility(cherche ? View.GONE : View.VISIBLE); champ.setVisibility(cherche ? View.GONE : View.VISIBLE); accueil.setVisibility(View.VISIBLE); page.setVisibility(View.GONE); }

  private void ouvrir(String b) { rate = false; base = b; dire("Connexion au PC…", "", true); page.loadUrl(b); }

  private void chercher() {
    if (encours) return; encours = true; final int moi = ++essai; final String avant = base;
    dire("Recherche du PC…", "Le téléphone et le PC doivent être sur le même Wi-Fi.", true);
    new Thread() { public void run() {
      final String trouve = avant != null && Recherche.estPanneau(avant) ? avant : Recherche.chercher(Recherche.voisins());
      runOnUiThread(new Runnable() { public void run() {
        encours = false; if (moi != essai || isFinishing()) return;
        if (trouve == null) dire("PC introuvable", "Vérifie que Panneau PC est ouvert sur le PC et que le téléphone est sur le même Wi-Fi.", false);
        else { garde().edit().putString("base", trouve).apply(); ouvrir(trouve); } } });
    } }.start();
  }

  @Override protected void onResume() { super.onResume(); page.onResume(); if (accueil.getVisibility() == View.VISIBLE && bouton.getVisibility() == View.VISIBLE && champ.getText().length() == 0) chercher(); }
  @Override protected void onPause() { page.onPause(); super.onPause(); }
  @Override protected void onDestroy() { page.destroy(); super.onDestroy(); }
}
