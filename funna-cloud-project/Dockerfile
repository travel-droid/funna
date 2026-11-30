FROM wordpress:php8.2-apache
COPY custom.ini /usr/local/etc/php/conf.d/custom.ini
COPY wp-content/themes/funna-theme /var/www/html/wp-content/themes/funna-theme
RUN chown -R www-data:www-data /var/www/html/wp-content/themes/funna-theme
EXPOSE 80