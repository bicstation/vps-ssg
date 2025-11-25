<?php
/**
 * The base configuration for WordPress
 *
 * The wp-config.php creation script uses this file during the installation.
 * You don't have to use the website, you can copy this file to "wp-config.php"
 * and fill in the values.
 *
 * This file contains the following configurations:
 *
 * * Database settings
 * * Secret keys
 * * Database table prefix
 * * ABSPATH
 *
 * @link https://developer.wordpress.org/advanced-administration/wordpress/wp-config/
 *
 * @package WordPress
 */

// ** Database settings - You can get this info from your web host ** //
/** The name of the database for WordPress */
define( 'DB_NAME', 'wp_bic_saving' );

/** Database username */
define( 'DB_USER', 'wp_bic_saving' );

/** Database password */
define( 'DB_PASSWORD', 'myS3cret_BIC0m!' );

/** Database hostname */
define( 'DB_HOST', 'localhost' );

/** Database charset to use in creating database tables. */
define( 'DB_CHARSET', 'utf8mb4' );

/** The database collate type. Don't change this if in doubt. */
define( 'DB_COLLATE', '' );

/**#@+
 * Authentication unique keys and salts.
 *
 * Change these to different unique phrases! You can generate these using
 * the {@link https://api.wordpress.org/secret-key/1.1/salt/ WordPress.org secret-key service}.
 *
 * You can change these at any point in time to invalidate all existing cookies.
 * This will force all users to have to log in again.
 *
 * @since 2.6.0
 */
define( 'AUTH_KEY',         'l~dRZ=P.1b1fDoy/uxK{]eXOHQY]^+7$l4L[s}+]Vx7qRI``whN2/oz6e_I@anyH' );
define( 'SECURE_AUTH_KEY',  '<xrBHc;+2`9%nZHY7VXM}fZcCOLb*Wo+SFUfw,r*@P{+gUjbfL!7;t3(`xas5fRu' );
define( 'LOGGED_IN_KEY',    'gI._{3R$vLq|$]/iAB:{/{/acE(Ox@sq-H8l7fDAkI#YVbo>q.z$c]5M;sDSa!xF' );
define( 'NONCE_KEY',        'fyz8TCQR+ejEiZl(USnQrqo3jhZBR(E^.74]c6Ji1~M9{*BRfRcJ)[pw@eG|-7Q(' );
define( 'AUTH_SALT',        'd~`+87v7gr}j:f S-DPhKzTymGH;uWC.<dW:AYVS:hdv:$%11J^Uol@$]k42WdF>' );
define( 'SECURE_AUTH_SALT', '|{p5YU}%Cxs@)e8AHopuY`yV%C76<[0>G?3OIi`^Y_.YH{EZ]2,K`!j}znLhR!*o' );
define( 'LOGGED_IN_SALT',   'WvESJ*0Vla<^^1 bP<mJ~mc2?Fz ]KBtt,)!ZdNjoN?%.)?K{3UR[_5U,FW]&~OL' );
define( 'NONCE_SALT',       '4VI(&u]R7AS=RvNHEi{8/vvCBZCRV]kTB5,08*X&:>EA#PY9l(2a{u)!+C%Y}*uz' );

/**#@-*/

/**
 * WordPress database table prefix.
 *
 * You can have multiple installations in one database if you give each
 * a unique prefix. Only numbers, letters, and underscores please!
 *
 * At the installation time, database tables are created with the specified prefix.
 * Changing this value after WordPress is installed will make your site think
 * it has not been installed.
 *
 * @link https://developer.wordpress.org/advanced-administration/wordpress/wp-config/#table-prefix
 */
$table_prefix = 'wp_';

/**
 * For developers: WordPress debugging mode.
 *
 * Change this to true to enable the display of notices during development.
 * It is strongly recommended that plugin and theme developers use WP_DEBUG
 * in their development environments.
 *
 * For information on other constants that can be used for debugging,
 * visit the documentation.
 *
 * @link https://developer.wordpress.org/advanced-administration/debug/debug-wordpress/
 */
define( 'WP_DEBUG', false );

/* Add any custom values between this line and the "stop editing" line. */



/* That's all, stop editing! Happy publishing. */

/** Absolute path to the WordPress directory. */
if ( ! defined( 'ABSPATH' ) ) {
	define( 'ABSPATH', __DIR__ . '/' );
}

/** Sets up WordPress vars and included files. */
require_once ABSPATH . 'wp-settings.php';
