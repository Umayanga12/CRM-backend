FROM nginx:alpine

# Remove default configuration
RUN rm /etc/nginx/conf.d/default.conf

# Copy custom configuration
COPY crm.conf /etc/nginx/conf.d/crm.conf

# Expose port (internal to container)
EXPOSE 80

CMD ["nginx", "-g", "daemon off;"]
