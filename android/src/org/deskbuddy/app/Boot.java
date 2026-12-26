package org.deskbuddy.app;

import android.content.BroadcastReceiver;
import android.content.Context;
import android.content.Intent;

/** Opens deskbuddy when the tablet starts. */
public class Boot extends BroadcastReceiver {
    @Override public void onReceive(Context c, Intent i) {
        if (Intent.ACTION_BOOT_COMPLETED.equals(i.getAction())) c.startActivity(new Intent(c, MainActivity.class).addFlags(Intent.FLAG_ACTIVITY_NEW_TASK));
    }
}
